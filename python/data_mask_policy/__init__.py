"""Offline policy-driven masking for JSON-compatible Python data."""
from __future__ import annotations

import inspect
import ipaddress
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from types import CoroutineType
from typing import Literal, TypeAlias, TypedDict, cast

__all__ = [
    "CompiledPolicy",
    "CustomStrategy",
    "JsonScalar",
    "JsonValue",
    "Limits",
    "MaskCondition",
    "MaskContext",
    "MaskError",
    "MaskErrorCode",
    "MaskPolicy",
    "MaskReport",
    "MaskResult",
    "MaskRule",
    "MaskStrategy",
    "MaskStrategyOptions",
    "Masker",
    "PolicyValidation",
    "compile_policy",
    "create_masker",
    "explain_policy",
    "mask_account",
    "mask_card",
    "mask_email",
    "mask_identifier",
    "mask_ip",
    "mask_name",
    "mask_object",
    "mask_phone",
    "mask_string",
    "redact",
    "validate_policy",
]

JsonScalar: TypeAlias = "None | str | int | float | bool"
JsonValue: TypeAlias = "JsonScalar | list[JsonValue] | dict[str, JsonValue]"
MaskContext: TypeAlias = "dict[str, JsonScalar]"
CustomStrategy: TypeAlias = "Callable[[JsonValue, dict[str, JsonValue]], JsonValue]"
MaskErrorCode: TypeAlias = Literal[
    "INVALID_POLICY", "INVALID_RULE", "INVALID_PATH", "UNKNOWN_STRATEGY", "INVALID_STRATEGY_OPTIONS",
    "UNSUPPORTED_SCHEMA_VERSION", "POLICY_CONFLICT", "INVALID_CONTEXT", "MISSING_REQUIRED_FIELD",
    "INVALID_VALUE", "UNSUPPORTED_INPUT", "CIRCULAR_REFERENCE", "DEPTH_LIMIT_EXCEEDED",
    "NODE_LIMIT_EXCEEDED", "ARRAY_LIMIT_EXCEEDED", "STRING_LIMIT_EXCEEDED", "WILDCARD_LIMIT_EXCEEDED",
    "WORK_LIMIT_EXCEEDED", "TEXT_LIMIT_EXCEEDED", "POLICY_LIMIT_EXCEEDED", "CUSTOM_STRATEGY_FAILED",
    "INVALID_STRATEGY_RESULT",
]


class Limits(TypedDict, total=False):
    maxRules: int
    maxPathLength: int
    maxPathSegments: int
    maxConditionDepth: int
    maxDepth: int
    maxNodes: int
    maxArrayLength: int
    maxStringLength: int
    maxWildcardMatches: int
    maxWork: int
    maxTextSize: int


class MaskStrategyOptions(TypedDict, total=False):
    maskChar: str
    visiblePrefix: int
    visibleSuffix: int
    maskLength: int
    preserveLength: bool
    replacement: JsonValue
    invalidInput: Literal["redact", "error"]


MaskStrategy: TypeAlias = Literal[
    "redact", "remove", "replace", "partial", "prefix", "suffix", "full", "email", "phone", "card",
    "name", "identifier", "account", "ip", "aadhaar", "pan", "ssn", "sin", "passport", "iban",
]


class _All(TypedDict):
    all: list[MaskCondition]


class _Any(TypedDict):
    any: list[MaskCondition]


class _Exists(TypedDict):
    field: str
    operator: Literal["exists"]


class _Equality(TypedDict):
    field: str
    operator: Literal["equals", "notEquals"]
    value: JsonScalar


class _Membership(TypedDict):
    field: str
    operator: Literal["in", "notIn"]
    value: list[JsonScalar]


MaskCondition: TypeAlias = "_All | _Any | _Exists | _Equality | _Membership"


class _RuleRequired(TypedDict):
    id: str
    path: str
    strategy: str


class MaskRule(_RuleRequired, total=False):
    description: str
    options: MaskStrategyOptions | dict[str, JsonValue]
    priority: int
    required: bool
    when: MaskCondition


class _PolicyRequired(TypedDict):
    schemaVersion: Literal[1]
    rules: list[MaskRule]


class MaskPolicy(_PolicyRequired, total=False):
    id: str
    version: str
    defaultAction: Literal["preserve", "remove"]
    allowPaths: list[str]


class _RuleReport(TypedDict):
    id: str
    strategy: str
    matched: int
    selected: int
    status: Literal["matched", "unmatched", "skipped"]


class MaskReport(TypedDict):
    policyId: str | None
    policyVersion: str | None
    defaultAction: Literal["preserve", "remove"]
    matchedRules: int
    maskedFields: int
    removedFields: int
    projectedFields: int
    unmatchedRules: int
    skippedRules: int
    rules: list[_RuleReport]


class MaskResult(TypedDict):
    data: JsonValue
    report: MaskReport


class _ValidationErrorRequired(TypedDict):
    code: MaskErrorCode


class _ValidationError(_ValidationErrorRequired, total=False):
    ruleIndex: int
    otherRuleIndex: int


class PolicyValidation(TypedDict):
    valid: bool
    errors: list[_ValidationError]


class MaskError(Exception):
    """Stable error code and optional zero-based configuration indices."""

    def __init__(
        self, code: MaskErrorCode, rule_index: int | None = None, other_rule_index: int | None = None
    ) -> None:
        super().__init__(code)
        self.code = code
        self.rule_index = rule_index
        self.other_rule_index = other_rule_index


@dataclass(frozen=True, slots=True)
class _Bounds:
    maxRules: int = 512
    maxPathLength: int = 1024
    maxPathSegments: int = 32
    maxConditionDepth: int = 8
    maxDepth: int = 64
    maxNodes: int = 250_000
    maxArrayLength: int = 50_000
    maxStringLength: int = 65_536
    maxWildcardMatches: int = 100_000
    maxWork: int = 1_000_000
    maxTextSize: int = 4_000_000


_DEFAULTS = _Bounds()
_FORBIDDEN = frozenset({"__proto__", "prototype", "constructor"})
_SAFE_INT = (1 << 53) - 1
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
_INDEX = re.compile(r"0|[1-9][0-9]*")
_CONTROL = re.compile(r"[\x00-\x20\x7f]")
_SURROGATE = re.compile(r"[\ud800-\udfff]")
Dict: TypeAlias = "dict[str, JsonValue]"


@dataclass(slots=True)
class _Budget:
    limits: _Bounds
    nodes: int = 0
    text: int = 0

    def count(self, depth: int) -> None:
        if depth > self.limits.maxDepth:
            raise MaskError("DEPTH_LIMIT_EXCEEDED")
        self.nodes += 1
        if self.nodes > self.limits.maxNodes:
            raise MaskError("NODE_LIMIT_EXCEEDED")

    def string(self, value: str, code: MaskErrorCode) -> None:
        if len(value) > self.limits.maxStringLength:
            raise MaskError("STRING_LIMIT_EXCEEDED")
        if _SURROGATE.search(value):
            raise MaskError(code)
        self.text += len(value)
        if self.text > self.limits.maxTextSize:
            raise MaskError("TEXT_LIMIT_EXCEEDED")


def _copy(
    value: object, budget: _Budget, code: MaskErrorCode, depth: int = 0, ancestors: set[int] | None = None
) -> JsonValue:
    budget.count(depth)
    if value is None or type(value) is bool:
        return value
    if type(value) is str:
        budget.string(value, code)
        return value
    if type(value) is int:
        if -_SAFE_INT <= value <= _SAFE_INT:
            return value
        raise MaskError(code)
    if type(value) is float:
        if math.isfinite(value) and (not value.is_integer() or abs(value) <= _SAFE_INT):
            return int(value) if value.is_integer() else value
        raise MaskError(code)
    if type(value) is not list and type(value) is not dict:
        raise MaskError(code)
    if ancestors is None:
        ancestors = set()
    identity = id(value)
    if identity in ancestors:
        raise MaskError("CIRCULAR_REFERENCE")
    ancestors.add(identity)
    try:
        if type(value) is list:
            if len(value) > budget.limits.maxArrayLength:
                raise MaskError("ARRAY_LIMIT_EXCEEDED")
            return [_copy(item, budget, code, depth + 1, ancestors) for item in value]
        output: Dict = {}
        for key, item in cast(dict[object, object], value).items():
            if type(key) is not str or key in _FORBIDDEN:
                raise MaskError(code)
            budget.string(key, code)
            output[key] = _copy(item, budget, code, depth + 1, ancestors)
        return output
    finally:
        ancestors.remove(identity)


def _record(value: object, code: MaskErrorCode) -> Dict:
    if type(value) is not dict:
        raise MaskError(code)
    return cast(Dict, value)


def _keys(value: Dict, allowed: tuple[str, ...], code: MaskErrorCode) -> None:
    if any(key not in allowed for key in value):
        raise MaskError(code)


class _Wildcard:
    __slots__ = ()


_WILDCARD = _Wildcard()
_Segment: TypeAlias = "str | int | _Wildcard"
_Path: TypeAlias = "tuple[_Segment, ...]"


def _path(value: JsonValue, limits: _Bounds) -> _Path:
    code: MaskErrorCode = "INVALID_PATH"
    if not isinstance(value, str) or not value or len(value) > limits.maxPathLength:
        raise MaskError(code)
    path = value
    segments: list[_Segment] = []
    cursor = 0

    def push(segment: _Segment) -> None:
        if isinstance(segment, str) and (not segment or segment in _FORBIDDEN):
            raise MaskError(code)
        segments.append(segment)
        if len(segments) > limits.maxPathSegments:
            raise MaskError(code)

    def name() -> None:
        nonlocal cursor
        characters: list[str] = []
        while cursor < len(path) and path[cursor] not in ".[]":
            character = path[cursor]
            cursor += 1
            if character == "\\":
                if cursor == len(path) or path[cursor] not in ".[]\\":
                    raise MaskError(code)
                character = path[cursor]
                cursor += 1
            characters.append(character)
        push("".join(characters))

    if path[0] != "[":
        name()
    while cursor < len(path):
        if path[cursor] == ".":
            cursor += 1
            name()
        elif path[cursor] == "[":
            end = path.find("]", cursor + 1)
            if end == -1:
                raise MaskError(code)
            token = path[cursor + 1:end]
            if token == "*":
                push(_WILDCARD)
            elif len(token) <= 16 and _INDEX.fullmatch(token) and int(token) <= _SAFE_INT:
                push(int(token))
            else:
                raise MaskError(code)
            cursor = end + 1
        else:
            raise MaskError(code)
    return tuple(segments)


def _overlap(left: _Path, right: _Path) -> bool:
    return all(
        a == b or (a is _WILDCARD and isinstance(b, int)) or (b is _WILDCARD and isinstance(a, int))
        for a, b in zip(left, right)
    )


def _is_scalar(value: JsonValue) -> bool:
    return not isinstance(value, (list, dict))


def _scalar_key(value: JsonScalar) -> tuple[str, JsonScalar]:
    if isinstance(value, bool):
        return ("boolean", value)
    if isinstance(value, (int, float)):
        return ("number", value)
    return ("null" if value is None else "string", value)


_Check: TypeAlias = "Callable[[MaskContext], bool]"


def _condition(value: JsonValue, limits: _Bounds, depth: int = 1) -> _Check:
    code: MaskErrorCode = "INVALID_CONTEXT"
    if depth > limits.maxConditionDepth:
        raise MaskError("POLICY_LIMIT_EXCEEDED")
    item = _record(value, code)
    group_key = "all" if "all" in item else "any" if "any" in item else None
    if group_key:
        _keys(item, (group_key,), code)
        group = item[group_key]
        if not isinstance(group, list) or not group:
            raise MaskError(code)
        checks = [_condition(child, limits, depth + 1) for child in group]

        def group_check(context: MaskContext) -> bool:
            results = [check(context) for check in checks]
            return all(results) if group_key == "all" else any(results)

        return group_check
    key, operator = item.get("field"), item.get("operator")
    if not isinstance(key, str) or not _ID.fullmatch(key) or key in _FORBIDDEN:
        raise MaskError(code)
    if operator == "exists":
        _keys(item, ("field", "operator"), code)
        return lambda context: key in context
    _keys(item, ("field", "operator", "value"), code)
    if "value" not in item:
        raise MaskError(code)
    operand = item["value"]
    if operator in ("equals", "notEquals"):
        if not _is_scalar(operand):
            raise MaskError(code)
        choices = {_scalar_key(cast(JsonScalar, operand))}
    elif operator in ("in", "notIn"):
        if not isinstance(operand, list) or not operand or not all(_is_scalar(member) for member in operand):
            raise MaskError(code)
        choices = {_scalar_key(cast(JsonScalar, member)) for member in operand}
    else:
        raise MaskError(code)

    def compare(context: MaskContext) -> bool:
        if key not in context:
            raise MaskError(code)
        return (_scalar_key(context[key]) in choices) == (operator in ("equals", "in"))

    return compare

_VISIBLE = {
    "partial": (0, 4), "prefix": (0, 4), "suffix": (4, 0), "full": (0, 0),
    "phone": (0, 4), "card": (0, 4), "name": (1, 0), "identifier": (0, 4), "account": (0, 4),
    "aadhaar": (0, 4), "pan": (0, 2), "ssn": (0, 4), "sin": (0, 3), "passport": (0, 3), "iban": (0, 4),
}
_SPECIALIZED = frozenset({"email", "ip", "redact", "remove", "replace"})
_REDACTED = "[REDACTED]"


class _Removed:
    __slots__ = ()


_REMOVED = _Removed()


def _builtin(name: str) -> bool:
    return name in _VISIBLE or name in _SPECIALIZED


def _strategy_options(name: str, value: JsonValue, limits: _Bounds) -> MaskStrategyOptions:
    code: MaskErrorCode = "INVALID_STRATEGY_OPTIONS"
    opts = _record(value, code)
    if name == "remove":
        _keys(opts, (), code)
    elif name in ("replace", "redact"):
        _keys(opts, ("replacement",), code)
        if name == "replace" and "replacement" not in opts:
            raise MaskError(code)
        if name == "redact" and "replacement" in opts and not isinstance(opts["replacement"], str):
            raise MaskError(code)
    else:
        allowed = ["maskChar", "maskLength", "preserveLength", "invalidInput"]
        if name not in ("full", "email", "ip", "prefix"):
            allowed.append("visiblePrefix")
        if name not in ("full", "email", "ip", "suffix"):
            allowed.append("visibleSuffix")
        _keys(opts, tuple(allowed), code)
        for key in ("maskLength", "visiblePrefix", "visibleSuffix"):
            if key in opts:
                count = opts[key]
                if type(count) is not int or not (int(key == "maskLength") <= count <= limits.maxStringLength):
                    raise MaskError(code)
        if "maskChar" in opts and (not isinstance(opts["maskChar"], str) or len(opts["maskChar"]) != 1):
            raise MaskError(code)
        if "preserveLength" in opts and type(opts["preserveLength"]) is not bool:
            raise MaskError(code)
        if "maskLength" in opts and opts.get("preserveLength") is True:
            raise MaskError(code)
        if "invalidInput" in opts and opts["invalidInput"] not in ("redact", "error"):
            raise MaskError(code)
    return cast(MaskStrategyOptions, opts)


def _transform(name: str, value: JsonValue, opts: MaskStrategyOptions) -> JsonValue | _Removed:
    if name == "remove":
        return _REMOVED
    if name == "replace":
        return opts["replacement"]
    if name == "redact":
        return opts.get("replacement", _REDACTED)

    def invalid() -> str:
        if opts.get("invalidInput") == "error":
            raise MaskError("INVALID_VALUE")
        return _REDACTED

    if not isinstance(value, str) or not value:
        return invalid()

    def mask(count: int) -> str:
        return opts.get("maskChar", "*") * opts.get("maskLength", count if opts.get("preserveLength") else 3)

    def protect(output: str) -> str:
        return _REDACTED if output == value else output

    if name == "email":
        parts = value.split("@")
        if len(parts) != 2 or not all(parts) or _CONTROL.search(value):
            return invalid()
        local, domain = parts
        if len(local) < 2:
            return _REDACTED
        return protect(local[0] + mask(len(local) - 1) + "@" + domain)
    if name == "ip":
        if "%" in value:
            return invalid()
        try:
            ipaddress.ip_address(value)
        except ValueError:
            return invalid()
        return protect(mask(len(value)))
    if name in ("card", "phone"):
        digits = len(re.sub(r"[^0-9]", "", value))
        if name == "card":
            valid = re.search(r"[^0-9 -]", value) is None and 12 <= digits <= 19
        else:
            valid = (re.search(r"[^0-9 ()+-]", value) is None and 7 <= digits <= 15
                     and ("+" not in value or (value.startswith("+") and value.find("+", 1) == -1)))
        if not valid:
            return invalid()
    prefix, suffix = _VISIBLE[name]
    start, end = opts.get("visiblePrefix", prefix), opts.get("visibleSuffix", suffix)
    if start + end >= len(value):
        return _REDACTED
    return protect(value[:start] + mask(len(value) - start - end) + value[len(value) - end:])


def _individual(name: str, value: object, options: MaskStrategyOptions | None) -> str:
    config = {} if options is None else options
    opts = _strategy_options(name, _copy(config, _Budget(_DEFAULTS), "INVALID_STRATEGY_OPTIONS"), _DEFAULTS)
    text = value if type(value) is str else None
    if name != "redact" and text is not None:
        _Budget(_DEFAULTS).string(text, "INVALID_VALUE")
    result = cast(str, _transform(name, text, opts))
    _Budget(_DEFAULTS).string(result, "INVALID_VALUE")
    return result


def mask_string(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("partial", value, options)


def mask_email(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("email", value, options)


def mask_phone(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("phone", value, options)


def mask_card(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("card", value, options)


def mask_name(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("name", value, options)


def mask_identifier(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("identifier", value, options)


def mask_account(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("account", value, options)


def mask_ip(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("ip", value, options)


def redact(value: object, options: MaskStrategyOptions | None = None) -> str:
    return _individual("redact", value, options)


_Transform: TypeAlias = "Callable[[JsonValue, _Budget], JsonValue | _Removed]"


@dataclass(frozen=True, slots=True)
class _Rule:
    index: int
    id: str
    path: _Path
    name: str
    priority: int
    required: bool
    check: _Check | None
    apply: _Transform


@dataclass(frozen=True, slots=True)
class _Configuration:
    limits: _Bounds
    strict: bool
    id: str | None
    version: str | None
    rules: tuple[_Rule, ...]
    allowed: tuple[_Path, ...]


def _settings(
    limits: Limits | None, strategies: dict[str, CustomStrategy] | None
) -> tuple[_Bounds, dict[str, CustomStrategy]]:
    code: MaskErrorCode = "INVALID_POLICY"
    result: dict[str, int] = {}
    if limits is not None:
        if type(limits) is not dict:
            raise MaskError(code)
        defaults = _Bounds.__dataclass_fields__
        caps = {"maxRules": 1024, "maxDepth": 128, "maxPathSegments": 64}
        for name, maximum in limits.items():
            if type(name) is not str or name not in defaults or type(maximum) is not int:
                raise MaskError(code)
            cap = caps.get(name, cast(int, getattr(_DEFAULTS, name)) * 4)
            if not 1 <= maximum <= cap:
                raise MaskError(code)
            result[name] = maximum
    custom: dict[str, CustomStrategy] = {}
    if strategies is not None:
        if type(strategies) is not dict:
            raise MaskError(code)
        for name, strategy in strategies.items():
            if (type(name) is not str or not _ID.fullmatch(name) or name in _FORBIDDEN or _builtin(name)
                    or not callable(strategy) or inspect.iscoroutinefunction(strategy)
                    or inspect.isasyncgenfunction(strategy) or inspect.isgeneratorfunction(strategy)):
                raise MaskError(code)
            custom[name] = strategy
    return _Bounds(**result), custom


def _rule(value: JsonValue, index: int, limits: _Bounds, custom: dict[str, CustomStrategy]) -> _Rule:
    code: MaskErrorCode = "INVALID_RULE"
    rule = _record(value, code)
    _keys(rule, ("id", "path", "strategy", "description", "options", "priority", "required", "when"), code)
    identifier, name = rule.get("id"), rule.get("strategy")
    priority, required = rule.get("priority", 0), rule.get("required", False)
    if (not isinstance(identifier, str) or not _ID.fullmatch(identifier)
            or type(priority) is not int or type(required) is not bool
            or ("description" in rule and not isinstance(rule["description"], str))):
        raise MaskError(code)
    path = _path(rule.get("path"), limits)
    if not isinstance(name, str):
        raise MaskError("UNKNOWN_STRATEGY")
    options = rule.get("options", {})
    apply: _Transform
    if _builtin(name):
        opts = _strategy_options(name, options, limits)
        apply = lambda value, budget: _transform(name, value, opts)
    else:
        callback = custom.get(name)
        if callback is None:
            raise MaskError("UNKNOWN_STRATEGY")
        custom_options = _record(options, "INVALID_STRATEGY_OPTIONS")

        def invoke(value: JsonValue, budget: _Budget) -> JsonValue:
            input_value = _copy(value, budget, "UNSUPPORTED_INPUT")
            config = cast(Dict, _copy(custom_options, budget, "INVALID_STRATEGY_OPTIONS"))
            try:
                result: object = callback(input_value, config)
            except Exception:  # noqa: BLE001, S110  Deliberately discard the original exception and its payload.
                pass
            else:
                if type(result) is CoroutineType:
                    result.close()
                    raise MaskError("INVALID_STRATEGY_RESULT")
                return cast(JsonValue, result)
            raise MaskError("CUSTOM_STRATEGY_FAILED")

        apply = invoke
    check = _condition(rule["when"], limits) if "when" in rule else None
    return _Rule(index, identifier, path, name, priority, required, check, apply)


def _compile(
    policy: object, limits: Limits | None, strategies: dict[str, CustomStrategy] | None
) -> _Configuration:
    bounds, custom = _settings(limits, strategies)
    code: MaskErrorCode = "INVALID_POLICY"
    config = _record(_copy(policy, _Budget(bounds), code), code)
    _keys(config, ("schemaVersion", "id", "version", "defaultAction", "allowPaths", "rules"), code)
    schema_version = config.get("schemaVersion")
    if type(schema_version) is not int or schema_version != 1:
        raise MaskError("UNSUPPORTED_SCHEMA_VERSION")
    for key in ("id", "version"):
        if key in config:
            item = config[key]
            if not isinstance(item, str) or not _ID.fullmatch(item):
                raise MaskError(code)
    default_action, rules, allow_paths = config.get("defaultAction", "preserve"), config.get("rules"), config.get(
        "allowPaths", []
    )
    if default_action not in ("preserve", "remove") or not isinstance(rules, list) or not isinstance(allow_paths, list):
        raise MaskError(code)
    if "allowPaths" in config and default_action != "remove":
        raise MaskError(code)
    if len(rules) > bounds.maxRules or len(allow_paths) > bounds.maxRules:
        raise MaskError("POLICY_LIMIT_EXCEEDED")
    identifiers: set[str] = set()
    compiled: list[_Rule] = []
    for index, value in enumerate(rules):
        try:
            rule = _rule(value, index, bounds, custom)
            if rule.id in identifiers:
                raise MaskError("INVALID_RULE")
        except MaskError as error:
            raise MaskError(error.code, index) from None
        identifiers.add(rule.id)
        compiled.append(rule)
    for index, left in enumerate(compiled):
        for other_index, right in enumerate(compiled[:index]):
            if _overlap(left.path, right.path) and (len(left.path) != len(right.path) or left.priority == right.priority):
                raise MaskError("POLICY_CONFLICT", index, other_index)
    allowed = tuple(_path(path, bounds) for path in allow_paths)
    for rule in compiled:
        if any(len(rule.path) < len(path) and _overlap(rule.path, path) for path in allowed):
            raise MaskError("POLICY_CONFLICT", rule.index)
    return _Configuration(
        bounds, default_action == "remove", cast("str | None", config.get("id")),
        cast("str | None", config.get("version")), tuple(compiled), allowed,
    )

@dataclass(slots=True)
class _Plan:
    allowed: bool = False
    children: dict[str | int, _Plan] = field(default_factory=dict)
    rule: _Rule | None = None


@dataclass(slots=True)
class _Counters:
    work: int = 0
    wildcards: int = 0


def _locate(
    value: JsonValue, node: _Plan, path: _Path, at: int, limits: _Bounds, counters: _Counters,
    match: Callable[[_Plan], None],
) -> int:
    counters.work += 1
    if counters.work > limits.maxWork:
        raise MaskError("WORK_LIMIT_EXCEEDED")
    if at == len(path):
        match(node)
        return 1
    step = path[at]

    def descend(key: str | int, item: JsonValue) -> int:
        child = node.children.get(key)
        if child is None:
            child = _Plan()
            node.children[key] = child
        return _locate(item, child, path, at + 1, limits, counters, match)

    if isinstance(value, list):
        if step is _WILDCARD:
            counters.wildcards += len(value)
            if counters.wildcards > limits.maxWildcardMatches:
                raise MaskError("WILDCARD_LIMIT_EXCEEDED")
            return sum(descend(index, item) for index, item in enumerate(value))
        if isinstance(step, int) and step < len(value):
            return descend(step, value[step])
    elif isinstance(value, dict) and isinstance(step, str) and step in value:
        return descend(step, value[step])
    return 0


def _render(
    value: JsonValue, node: _Plan | None, strict: bool, root: bool, budget: _Budget, report: MaskReport | None
) -> JsonValue | _Removed:
    allowed = node is not None and node.allowed
    rule = node.rule if node is not None and not root and (allowed or not strict) else None
    if rule is not None:
        try:
            result = rule.apply(value, budget)
            if report is not None:
                report["rules"][rule.index]["selected"] += 1
            if result is _REMOVED:
                if report is not None:
                    report["removedFields"] += 1
                return _REMOVED
            # Test the exact type without consulting attributes on an unsupported object.
            if strict and (type(result) is list or type(result) is dict):
                raise MaskError("INVALID_STRATEGY_RESULT")
            output = _copy(result, budget, "INVALID_STRATEGY_RESULT")
            if report is not None:
                report["maskedFields"] += 1
            return output
        except MaskError as error:
            raise MaskError(error.code, rule.index) from None
    structural = node is not None and bool(node.children)
    if strict and not root and not allowed and not structural:
        return _REMOVED
    if not strict and not structural:
        return value
    if not isinstance(value, (list, dict)):
        return None if strict and root else value
    container: Dict | list[JsonValue] = [] if isinstance(value, list) else {}
    entries = enumerate(value) if isinstance(value, list) else value.items()
    for key, item in entries:
        child = node.children.get(key) if node is not None else None
        member = _render(item, child, strict, False, budget, report)
        if isinstance(member, _Removed):
            explicit = child and child.rule and child.rule.name == "remove" and (not strict or child.allowed)
            if report is not None and not explicit:
                report["projectedFields"] += 1
        elif isinstance(container, list):
            container.append(member)
        else:
            container[cast(str, key)] = member
    if strict and not root and not allowed and not container:
        return _REMOVED
    return container


def _allow(node: _Plan) -> None:
    node.allowed = True


def _resolve(rule: _Rule, node: _Plan) -> None:
    if node.rule is None or node.rule.priority < rule.priority:
        node.rule = rule


def _run(config: _Configuration, data: JsonValue, context: MaskContext | None, report: MaskReport | None) -> JsonValue:
    limits = config.limits
    attributes = _record(_copy({} if context is None else context, _Budget(limits), "INVALID_CONTEXT"), "INVALID_CONTEXT")
    if not all(_is_scalar(value) for value in attributes.values()):
        raise MaskError("INVALID_CONTEXT")
    value = _copy(data, _Budget(limits), "UNSUPPORTED_INPUT")
    root, counters = _Plan(), _Counters()
    for allowed in config.allowed:
        _locate(value, root, allowed, 0, limits, counters, _allow)
    for rule in config.rules:
        try:
            if rule.check and not rule.check(cast(MaskContext, attributes)):
                if report is not None:
                    report["skippedRules"] += 1
                continue
            matched = _locate(
                value, root, rule.path, 0, limits, counters, partial(_resolve, rule)
            )
            if not matched and rule.required:
                raise MaskError("MISSING_REQUIRED_FIELD")
        except MaskError as error:
            raise MaskError(error.code, rule.index) from None
        if report is not None:
            report["rules"][rule.index]["matched"] = matched
            report["rules"][rule.index]["status"] = "matched" if matched else "unmatched"
            count_key: Literal["matchedRules", "unmatchedRules"] = "matchedRules" if matched else "unmatchedRules"
            report[count_key] += 1
    result = _render(value, root, config.strict, True, _Budget(limits), report)
    return _copy(result, _Budget(limits), "INVALID_STRATEGY_RESULT")


@dataclass(frozen=True, slots=True)
class CompiledPolicy:
    """Reusable policy snapshot. Build one with compile_policy or create_masker."""

    _config: _Configuration = field(repr=False)

    def apply(self, data: JsonValue, *, context: MaskContext | None = None) -> JsonValue:
        return _run(self._config, data, context, None)

    def apply_with_report(self, data: JsonValue, *, context: MaskContext | None = None) -> MaskResult:
        config = self._config
        report: MaskReport = {
            "policyId": config.id, "policyVersion": config.version,
            "defaultAction": "remove" if config.strict else "preserve",
            "matchedRules": 0, "maskedFields": 0, "removedFields": 0, "projectedFields": 0,
            "unmatchedRules": 0, "skippedRules": 0,
            "rules": [
                {"id": rule.id, "strategy": rule.name, "matched": 0, "selected": 0, "status": "skipped"}
                for rule in config.rules
            ],
        }
        return {"data": _run(config, data, context, report), "report": report}


def validate_policy(
    policy: object, *, limits: Limits | None = None, strategies: dict[str, CustomStrategy] | None = None
) -> PolicyValidation:
    try:
        _compile(policy, limits, strategies)
    except MaskError as error:
        detail: _ValidationError = {"code": error.code}
        if error.rule_index is not None:
            detail["ruleIndex"] = error.rule_index
        if error.other_rule_index is not None:
            detail["otherRuleIndex"] = error.other_rule_index
        return {"valid": False, "errors": [detail]}
    return {"valid": True, "errors": []}


def compile_policy(
    policy: MaskPolicy, *, limits: Limits | None = None, strategies: dict[str, CustomStrategy] | None = None
) -> CompiledPolicy:
    return CompiledPolicy(_compile(policy, limits, strategies))


Masker = CompiledPolicy
create_masker = compile_policy


def mask_object(
    data: JsonValue, policy: MaskPolicy, *, context: MaskContext | None = None,
    limits: Limits | None = None, strategies: dict[str, CustomStrategy] | None = None,
) -> JsonValue:
    return compile_policy(policy, limits=limits, strategies=strategies).apply(data, context=context)


def explain_policy(
    policy: MaskPolicy, synthetic_data: JsonValue, *, context: MaskContext | None = None,
    limits: Limits | None = None, strategies: dict[str, CustomStrategy] | None = None,
) -> MaskReport:
    return compile_policy(policy, limits=limits, strategies=strategies).apply_with_report(
        synthetic_data, context=context
    )["report"]
