import { isIP } from "node:net";
import { types } from "node:util";

export type JsonScalar = null | string | number | boolean;
export type JsonValue = JsonScalar | JsonValue[] | { [key: string]: JsonValue };
export type MaskContext = Record<string, JsonScalar>;
export type MaskCondition =
  | { all: MaskCondition[] }
  | { any: MaskCondition[] }
  | { field: string; operator: "exists" }
  | { field: string; operator: "equals" | "notEquals"; value: JsonScalar }
  | { field: string; operator: "in" | "notIn"; value: JsonScalar[] };

const visible = Object.freeze({
  partial: [0, 4], prefix: [0, 4], suffix: [4, 0], full: [0, 0],
  phone: [0, 4], card: [0, 4], name: [1, 0], identifier: [0, 4], account: [0, 4],
  aadhaar: [0, 4], pan: [0, 2], ssn: [0, 4], sin: [0, 3], passport: [0, 3], iban: [0, 4],
});
export type MaskStrategy = keyof typeof visible | "email" | "ip" | "redact" | "remove" | "replace";
export interface MaskStrategyOptions {
  maskChar?: string;
  visiblePrefix?: number;
  visibleSuffix?: number;
  maskLength?: number;
  preserveLength?: boolean;
  replacement?: JsonValue;
  invalidInput?: "redact" | "error";
}
export interface MaskRule {
  id: string;
  path: string;
  strategy: string;
  description?: string;
  options?: MaskStrategyOptions | Record<string, JsonValue>;
  priority?: number;
  required?: boolean;
  when?: MaskCondition;
}
export interface MaskPolicy {
  schemaVersion: 1;
  id?: string;
  version?: string;
  defaultAction?: "preserve" | "remove";
  allowPaths?: string[];
  rules: MaskRule[];
}
const defaults = Object.freeze({
  maxRules: 512, maxPathLength: 1024, maxPathSegments: 32, maxConditionDepth: 8,
  maxDepth: 64, maxNodes: 250_000, maxArrayLength: 50_000, maxStringLength: 65_536,
  maxWildcardMatches: 100_000, maxWork: 1_000_000, maxTextSize: 4_000_000,
});
export type Limits = Partial<Record<keyof typeof defaults, number>>;
export type CustomStrategy = (value: JsonValue, options: Record<string, JsonValue>) => JsonValue;
export interface MaskerOptions {
  limits?: Limits;
  strategies?: Record<string, CustomStrategy>;
}
export interface ApplyOptions { context?: MaskContext }
export interface MaskReport {
  policyId: string | null;
  policyVersion: string | null;
  defaultAction: "preserve" | "remove";
  matchedRules: number;
  maskedFields: number;
  removedFields: number;
  projectedFields: number;
  unmatchedRules: number;
  skippedRules: number;
  rules: { id: string; strategy: string; matched: number; selected: number; status: "matched" | "unmatched" | "skipped" }[];
}
export interface MaskResult { data: JsonValue; report: MaskReport }
export interface Masker {
  apply(data: JsonValue, options?: ApplyOptions): JsonValue;
  applyWithReport(data: JsonValue, options?: ApplyOptions): MaskResult;
}
export type CompiledPolicy = Masker;
export type MaskErrorCode =
  | "INVALID_POLICY" | "INVALID_RULE" | "INVALID_PATH" | "UNKNOWN_STRATEGY"
  | "INVALID_STRATEGY_OPTIONS" | "UNSUPPORTED_SCHEMA_VERSION" | "POLICY_CONFLICT"
  | "INVALID_CONTEXT" | "MISSING_REQUIRED_FIELD" | "INVALID_VALUE" | "UNSUPPORTED_INPUT"
  | "CIRCULAR_REFERENCE" | "DEPTH_LIMIT_EXCEEDED" | "NODE_LIMIT_EXCEEDED"
  | "ARRAY_LIMIT_EXCEEDED" | "STRING_LIMIT_EXCEEDED" | "WILDCARD_LIMIT_EXCEEDED"
  | "WORK_LIMIT_EXCEEDED" | "TEXT_LIMIT_EXCEEDED" | "POLICY_LIMIT_EXCEEDED"
  | "CUSTOM_STRATEGY_FAILED" | "INVALID_STRATEGY_RESULT";

export class MaskError extends Error {
  constructor(readonly code: MaskErrorCode, readonly ruleIndex?: number, readonly otherRuleIndex?: number) {
    super(code);
    this.name = "MaskError";
  }
}
type Bounds = Readonly<Record<keyof typeof defaults, number>>;
type Dict = Record<string, JsonValue>;
const forbidden = new Set(["__proto__", "prototype", "constructor"]);
const idPattern = /^[A-Za-z0-9][A-Za-z0-9._-]{0,95}(?![\s\S])/u;
const has = (value: object, key: PropertyKey): boolean => Object.hasOwn(value, key);

function fields(value: unknown, code: MaskErrorCode, array = false): [string, unknown][] {
  if (typeof value !== "object" || value === null || types.isProxy(value)) throw new MaskError(code);
  const prototype: unknown = Object.getPrototypeOf(value);
  if (array ? prototype !== Array.prototype : prototype !== Object.prototype && prototype !== null) {
    throw new MaskError(code);
  }
  const entries: [string, unknown][] = [];
  for (const key of Reflect.ownKeys(value)) {
    if (array && key === "length") continue;
    if (typeof key !== "string" || forbidden.has(key)) throw new MaskError(code);
    const desc = Object.getOwnPropertyDescriptor(value, key);
    if (!desc?.enumerable || !has(desc, "value")) throw new MaskError(code);
    entries.push([key, desc.value as unknown]);
  }
  return entries;
}

class Budget {
  private nodes = 0;
  private text = 0;
  constructor(readonly limits: Bounds) {}
  count(depth: number): void {
    if (depth > this.limits.maxDepth) throw new MaskError("DEPTH_LIMIT_EXCEEDED");
    if (++this.nodes > this.limits.maxNodes) throw new MaskError("NODE_LIMIT_EXCEEDED");
  }
  string(value: string, code: MaskErrorCode): void {
    if (value.length > this.limits.maxStringLength * 2) throw new MaskError("STRING_LIMIT_EXCEEDED");
    let length = 0;
    for (const character of value) {
      if (character.length === 1) {
        const unit = character.charCodeAt(0);
        if (unit >= 0xd800 && unit <= 0xdfff) throw new MaskError(code);
      }
      if (++length > this.limits.maxStringLength) throw new MaskError("STRING_LIMIT_EXCEEDED");
    }
    this.text += length;
    if (this.text > this.limits.maxTextSize) throw new MaskError("TEXT_LIMIT_EXCEEDED");
  }
}

function copy(value: unknown, budget: Budget, code: MaskErrorCode, depth = 0, ancestors = new Set<object>()): JsonValue {
  budget.count(depth);
  if (value === null || typeof value === "boolean") return value;
  if (typeof value === "string") {
    budget.string(value, code);
    return value;
  }
  if (typeof value === "number" && Number.isFinite(value) &&
    (!Number.isInteger(value) || Number.isSafeInteger(value))) return value === 0 ? 0 : value;
  if (typeof value !== "object" || types.isProxy(value)) throw new MaskError(code);
  if (ancestors.has(value)) throw new MaskError("CIRCULAR_REFERENCE");
  ancestors.add(value);
  try {
    if (Array.isArray(value)) {
      if (value.length > budget.limits.maxArrayLength) throw new MaskError("ARRAY_LIMIT_EXCEEDED");
      const entries = fields(value, code, true);
      if (entries.length !== value.length) throw new MaskError(code);
      return entries.map(([key, item], index) => {
        if (key !== String(index)) throw new MaskError(code);
        return copy(item, budget, code, depth + 1, ancestors);
      });
    }
    const result: Dict = {};
    for (const [key, item] of fields(value, code)) {
      budget.string(key, code);
      result[key] = copy(item, budget, code, depth + 1, ancestors);
    }
    return result;
  } finally {
    ancestors.delete(value);
  }
}

function record(value: unknown, code: MaskErrorCode): Dict {
  if (typeof value !== "object" || value === null || Array.isArray(value)) throw new MaskError(code);
  return value as Dict;
}

function keys(value: Dict, allowed: readonly string[], code: MaskErrorCode): void {
  if (Object.keys(value).some(key => !allowed.includes(key))) throw new MaskError(code);
}

const wildcard = Symbol("wildcard");
type Segment = string | number | typeof wildcard;
function pathOf(path: JsonValue, limits: Bounds): Segment[] {
  const code = "INVALID_PATH";
  if (typeof path !== "string" || !path || Array.from(path).length > limits.maxPathLength) throw new MaskError(code);
  const segments: Segment[] = [];
  let cursor = 0;
  const push = (segment: Segment): void => {
    if (typeof segment === "string" && (!segment || forbidden.has(segment))) throw new MaskError(code);
    segments.push(segment);
    if (segments.length > limits.maxPathSegments) throw new MaskError(code);
  };
  const name = (): void => {
    let key = "";
    while (cursor < path.length && !".[]".includes(path.charAt(cursor))) {
      let character = path.charAt(cursor++);
      if (character === "\\") {
        character = path.charAt(cursor++);
        if (!character || !".[]\\".includes(character)) throw new MaskError(code);
      }
      key += character;
    }
    push(key);
  };
  if (path[0] !== "[") name();
  while (cursor < path.length) {
    if (path[cursor] === ".") {
      cursor++;
      name();
    } else if (path[cursor] === "[") {
      const closing = path.indexOf("]", ++cursor);
      if (closing < 0) throw new MaskError(code);
      const token = path.slice(cursor, closing);
      if (token === "*") push(wildcard);
      else if (/^(0|[1-9][0-9]*)(?![\s\S])/u.test(token) && Number.isSafeInteger(Number(token))) push(Number(token));
      else throw new MaskError(code);
      cursor = closing + 1;
    } else throw new MaskError(code);
  }
  return segments;
}

const intersects = (a: Segment, b: Segment): boolean =>
  a === b || (a === wildcard && typeof b === "number") || (b === wildcard && typeof a === "number");
function overlap(a: Segment[], b: Segment[]): boolean {
  return a.slice(0, Math.min(a.length, b.length)).every((segment, index) => intersects(segment, b[index]));
}

const scalar = (value: JsonValue): value is JsonScalar => value === null || typeof value !== "object";
type Check = (context: MaskContext) => boolean;
function condition(value: JsonValue, limits: Bounds, depth = 1): Check {
  const code = "INVALID_CONTEXT";
  if (depth > limits.maxConditionDepth) throw new MaskError("POLICY_LIMIT_EXCEEDED");
  const item = record(value, code);
  const groupKey = has(item, "all") ? "all" : has(item, "any") ? "any" : null;
  if (groupKey) {
    keys(item, [groupKey], code);
    const group = item[groupKey];
    if (!Array.isArray(group) || !group.length) throw new MaskError(code);
    const checks = group.map(child => condition(child, limits, depth + 1));
    return context => {
      // Evaluate every clause so a missing comparison operand always fails closed.
      const results = checks.map(check => check(context));
      return groupKey === "all" ? results.every(Boolean) : results.some(Boolean);
    };
  }
  const { field, operator } = item;
  if (typeof field !== "string" || !idPattern.test(field) || forbidden.has(field)) throw new MaskError(code);
  if (operator === "exists") {
    keys(item, ["field", "operator"], code);
    return context => has(context, field);
  }
  keys(item, ["field", "operator", "value"], code);
  if (!has(item, "value")) throw new MaskError(code);
  const operand = item.value;
  if (operator === "equals" || operator === "notEquals") {
    if (!scalar(operand)) throw new MaskError(code);
    return context => {
      if (!has(context, field)) throw new MaskError(code);
      return (context[field] === operand) === (operator === "equals");
    };
  }
  if (operator !== "in" && operator !== "notIn") throw new MaskError(code);
  if (!Array.isArray(operand) || !operand.length || !operand.every(scalar)) throw new MaskError(code);
  const choices = new Set(operand);
  return context => {
    if (!has(context, field)) throw new MaskError(code);
    return choices.has(context[field]) === (operator === "in");
  };
}

const redacted = "[REDACTED]";
const removed = Symbol("removed");
const specialized = ["email", "ip", "redact", "remove", "replace"];
function builtIn(name: string): name is MaskStrategy {
  return has(visible, name) || specialized.includes(name);
}

function strategyOptions(name: MaskStrategy, value: JsonValue, limits: Bounds): MaskStrategyOptions {
  const code = "INVALID_STRATEGY_OPTIONS";
  const opts = record(value, code);
  if (name === "remove") keys(opts, [], code);
  else if (name === "replace" || name === "redact") {
    keys(opts, ["replacement"], code);
    if ((name === "replace" && !has(opts, "replacement")) ||
        (name === "redact" && has(opts, "replacement") && typeof opts.replacement !== "string")) {
      throw new MaskError(code);
    }
  } else {
    const adjustable = !["full", "email", "ip"].includes(name);
    const allowed = ["maskChar", "maskLength", "preserveLength", "invalidInput"];
    if (adjustable && name !== "prefix") allowed.push("visiblePrefix");
    if (adjustable && name !== "suffix") allowed.push("visibleSuffix");
    keys(opts, allowed, code);
    for (const key of ["maskLength", "visiblePrefix", "visibleSuffix"]) {
      if (!has(opts, key)) continue;
      const count = opts[key];
      if (typeof count !== "number" || !Number.isInteger(count) || count < (key === "maskLength" ? 1 : 0) ||
          count > limits.maxStringLength) throw new MaskError(code);
    }
    if (has(opts, "maskChar") && (typeof opts.maskChar !== "string" || Array.from(opts.maskChar).length !== 1)) {
      throw new MaskError(code);
    }
    if (has(opts, "preserveLength") && typeof opts.preserveLength !== "boolean") throw new MaskError(code);
    if (has(opts, "maskLength") && opts.preserveLength === true) throw new MaskError(code);
    if (has(opts, "invalidInput") && opts.invalidInput !== "redact" && opts.invalidInput !== "error") throw new MaskError(code);
  }
  return opts as MaskStrategyOptions;
}

function transform(name: MaskStrategy, value: JsonValue, options: MaskStrategyOptions): JsonValue | typeof removed {
  if (name === "remove") return removed;
  if (name === "replace") return options.replacement as JsonValue;
  if (name === "redact") return options.replacement ?? redacted;
  const invalid = (): string => {
    if (options.invalidInput === "error") throw new MaskError("INVALID_VALUE");
    return redacted;
  };
  if (typeof value !== "string" || value.length === 0) return invalid();
  const chars = Array.from(value);
  const protect = (output: string): string => output === value ? redacted : output;
  const mask = (count: number): string =>
    (options.maskChar ?? "*").repeat(options.maskLength ?? (options.preserveLength ? count : 3));
  if (name === "email") {
    const parts = value.split("@");
    if (parts.length !== 2 || !parts[0] || !parts[1] || /[\u0000-\u0020\u007f]/u.test(value)) return invalid();
    const local = Array.from(parts[0]);
    if (local.length < 2) return redacted;
    return protect(local[0] + mask(local.length - 1) + "@" + parts[1]);
  }
  if (name === "ip") {
    if (value.includes("%") || isIP(value) === 0) return invalid();
    return protect(mask(chars.length));
  }
  if (name === "card" || name === "phone") {
    const digits = value.replace(/[^0-9]/gu, "").length;
    const valid = name === "card"
      ? !/[^0-9 -]/u.test(value) && digits >= 12 && digits <= 19
      : !/[^0-9 ()+-]/u.test(value) && digits >= 7 && digits <= 15 &&
        (!value.includes("+") || (value.startsWith("+") && value.indexOf("+", 1) === -1));
    if (!valid) return invalid();
  }
  const [prefix, suffix] = visible[name];
  const start = options.visiblePrefix ?? prefix;
  const end = options.visibleSuffix ?? suffix;
  if (start + end >= chars.length) return redacted;
  return protect(chars.slice(0, start).join("") + mask(chars.length - start - end) +
    chars.slice(chars.length - end).join(""));
}

function individual(name: MaskStrategy, value: unknown, options: MaskStrategyOptions): string {
  const opts = strategyOptions(name, copy(options, new Budget(defaults), "INVALID_STRATEGY_OPTIONS"), defaults);
  // A scalar helper never traverses an arbitrary non-string argument.
  if (name !== "redact" && typeof value === "string") new Budget(defaults).string(value, "INVALID_VALUE");
  const result = transform(name, typeof value === "string" ? value : null, opts) as string;
  new Budget(defaults).string(result, "INVALID_VALUE");
  return result;
}

export const maskString = (value: unknown, options: MaskStrategyOptions = {}): string => individual("partial", value, options);
export const maskEmail = (value: unknown, options: MaskStrategyOptions = {}): string => individual("email", value, options);
export const maskPhone = (value: unknown, options: MaskStrategyOptions = {}): string => individual("phone", value, options);
export const maskCard = (value: unknown, options: MaskStrategyOptions = {}): string => individual("card", value, options);
export const maskName = (value: unknown, options: MaskStrategyOptions = {}): string => individual("name", value, options);
export const maskIdentifier = (value: unknown, options: MaskStrategyOptions = {}): string => individual("identifier", value, options);
export const maskAccount = (value: unknown, options: MaskStrategyOptions = {}): string => individual("account", value, options);
export const maskIP = (value: unknown, options: MaskStrategyOptions = {}): string => individual("ip", value, options);
export const redact = (value: unknown, options: MaskStrategyOptions = {}): string => individual("redact", value, options);

interface Rule {
  index: number;
  id: string;
  path: Segment[];
  name: string;
  priority: number;
  required: boolean;
  check?: Check;
  apply: (value: JsonValue, budget: Budget) => JsonValue | typeof removed;
}
interface Configuration {
  limits: Bounds;
  strict: boolean;
  id: string | null;
  version: string | null;
  rules: Rule[];
  allowed: Segment[][];
}

function settings(options: MaskerOptions): { limits: Bounds; custom: Map<string, CustomStrategy> } {
  const limits: Record<keyof Bounds, number> = { ...defaults };
  const custom = new Map<string, CustomStrategy>();
  for (const [key, value] of fields(options, "INVALID_POLICY")) {
    if (key === "limits") {
      for (const [name, maximum] of fields(value, "INVALID_POLICY")) {
        const option = name as keyof Bounds;
        if (!has(defaults, name) || typeof maximum !== "number" || !Number.isSafeInteger(maximum) ||
            maximum < 1 || maximum > defaults[option] * 4 || (option === "maxRules" && maximum > 1024) ||
            (option === "maxDepth" && maximum > 128) || (option === "maxPathSegments" && maximum > 64)) {
          throw new MaskError("INVALID_POLICY");
        }
        limits[option] = maximum;
      }
    } else if (key === "strategies") {
      for (const [name, strategy] of fields(value, "INVALID_POLICY")) {
        if (!idPattern.test(name) || builtIn(name) || typeof strategy !== "function" || types.isProxy(strategy) ||
            types.isAsyncFunction(strategy) || types.isGeneratorFunction(strategy)) throw new MaskError("INVALID_POLICY");
        custom.set(name, strategy as CustomStrategy);
      }
    } else throw new MaskError("INVALID_POLICY");
  }
  return { limits, custom };
}

function compile(policy: MaskPolicy, options: MaskerOptions): Configuration {
  const { limits, custom } = settings(options);
  const code = "INVALID_POLICY";
  const config = record(copy(policy, new Budget(limits), code), code);
  keys(config, ["schemaVersion", "id", "version", "defaultAction", "allowPaths", "rules"], code);
  if (config.schemaVersion !== 1) throw new MaskError("UNSUPPORTED_SCHEMA_VERSION");
  const { id = null, version = null, defaultAction = "preserve", rules, allowPaths = [] } = config;
  for (const key of ["id", "version"]) {
    if (has(config, key) && (typeof config[key] !== "string" || !idPattern.test(config[key] as string))) throw new MaskError(code);
  }
  if (defaultAction !== "preserve" && defaultAction !== "remove") throw new MaskError(code);
  if (!Array.isArray(rules) || !Array.isArray(allowPaths) || (has(config, "allowPaths") && defaultAction !== "remove")) {
    throw new MaskError(code);
  }
  if (rules.length > limits.maxRules || allowPaths.length > limits.maxRules) throw new MaskError("POLICY_LIMIT_EXCEEDED");
  const identifiers = new Set<string>();
  const compiled = rules.map((value, index): Rule => {
    try {
      const rule = record(value, "INVALID_RULE");
      keys(rule, ["id", "path", "strategy", "description", "options", "priority", "required", "when"], "INVALID_RULE");
      const { id, strategy, priority = 0, required = false } = rule;
      if (typeof id !== "string" || !idPattern.test(id) || identifiers.has(id) ||
          (has(rule, "description") && typeof rule.description !== "string") || typeof required !== "boolean" ||
          typeof priority !== "number" || !Number.isSafeInteger(priority)) throw new MaskError("INVALID_RULE");
      identifiers.add(id);
      const path = pathOf(rule.path, limits);
      if (typeof strategy !== "string") throw new MaskError("UNKNOWN_STRATEGY");
      const options = rule.options === undefined ? {} : rule.options;
      let apply: Rule["apply"];
      if (builtIn(strategy)) {
        const opts = strategyOptions(strategy, options, limits);
        apply = value => transform(strategy, value, opts);
      } else {
        const callback = custom.get(strategy);
        if (!callback) throw new MaskError("UNKNOWN_STRATEGY");
        const opts = record(options, "INVALID_STRATEGY_OPTIONS");
        apply = (value, budget) => {
          const input = copy(value, budget, "UNSUPPORTED_INPUT");
          const config = copy(opts, budget, "INVALID_STRATEGY_OPTIONS") as Dict;
          let result: unknown;
          try {
            result = callback(input, config);
          } catch {
            throw new MaskError("CUSTOM_STRATEGY_FAILED");
          }
          // Observe native rejected promises so a mistaken callback does not crash the process.
          if (types.isPromise(result)) {
            if (Object.getPrototypeOf(result) === Promise.prototype && !has(result, "constructor")) {
              void Promise.prototype.then.call(result, undefined, () => undefined);
            }
            throw new MaskError("INVALID_STRATEGY_RESULT");
          }
          return result as JsonValue; // Validated once at the output boundary below.
        };
      }
      const check = has(rule, "when") ? condition(rule.when, limits) : undefined;
      return { index, id, path, name: strategy, priority, required, check, apply };
    } catch (error) {
      if (!(error instanceof MaskError)) throw error;
      throw new MaskError(error.code, index);
    }
  });
  for (const [index, a] of compiled.entries()) {
    for (let other = 0; other < index; other++) {
      const b = compiled[other];
      if (overlap(a.path, b.path) && (a.path.length !== b.path.length || a.priority === b.priority)) {
        throw new MaskError("POLICY_CONFLICT", index, other);
      }
    }
  }
  const allowed = allowPaths.map(path => pathOf(path, limits));
  for (const rule of compiled) {
    if (allowed.some(path => rule.path.length < path.length && overlap(rule.path, path))) {
      throw new MaskError("POLICY_CONFLICT", rule.index);
    }
  }
  return { limits, strict: defaultAction === "remove", id: id as string | null, version: version as string | null,
    rules: compiled, allowed };
}

interface Plan {
  allowed: boolean;
  children: Map<string | number, Plan>;
  rule?: Rule;
}
const plan = (): Plan => ({ allowed: false, children: new Map() });
interface Counters { work: number; wildcards: number }

function locate(
  value: JsonValue, node: Plan, path: Segment[], at: number, limits: Bounds, counters: Counters,
  match: (node: Plan) => void,
): number {
  if (++counters.work > limits.maxWork) throw new MaskError("WORK_LIMIT_EXCEEDED");
  if (at === path.length) {
    match(node);
    return 1;
  }
  const step = path[at];
  const descend = (key: string | number, item: JsonValue): number => {
    let child = node.children.get(key);
    if (!child) {
      child = plan();
      node.children.set(key, child);
    }
    return locate(item, child, path, at + 1, limits, counters, match);
  };
  if (Array.isArray(value)) {
    if (step === wildcard) {
      counters.wildcards += value.length;
      if (counters.wildcards > limits.maxWildcardMatches) throw new MaskError("WILDCARD_LIMIT_EXCEEDED");
      let count = 0;
      for (const [index, item] of value.entries()) count += descend(index, item);
      return count;
    }
    if (typeof step === "number" && step < value.length) return descend(step, value[step]);
  } else if (value !== null && typeof value === "object" && typeof step === "string" && has(value, step)) {
    return descend(step, value[step]);
  }
  return 0;
}

function render(
  value: JsonValue, node: Plan | undefined, strict: boolean, root: boolean, budget: Budget, report?: MaskReport,
): JsonValue | typeof removed {
  const rule = root || (strict && !node?.allowed) ? undefined : node?.rule;
  if (rule) {
    try {
      const result = rule.apply(value, budget);
      if (report) report.rules[rule.index].selected++;
      if (result === removed) {
        if (report) report.removedFields++;
        return removed;
      }
      if (strict && result !== null && typeof result === "object") throw new MaskError("INVALID_STRATEGY_RESULT");
      const output = copy(result, budget, "INVALID_STRATEGY_RESULT");
      if (report) report.maskedFields++;
      return output;
    } catch (error) {
      if (!(error instanceof MaskError)) throw error;
      throw new MaskError(error.code, rule.index);
    }
  }
  const structural = node && node.children.size > 0;
  if (!root && strict && !node?.allowed && !structural) return removed;
  if (!strict && !structural) return value;
  if (value === null || typeof value !== "object") {
    return strict && !node?.allowed ? (root ? null : removed) : value;
  }
  const output: Dict | JsonValue[] = Array.isArray(value) ? [] : {};
  const entries = Array.isArray(value) ? value.entries() : Object.entries(value);
  for (const [key, item] of entries) {
    const child = node?.children.get(key);
    const result = render(item, child, strict, false, budget, report);
    if (result === removed) {
      if (report && !(child?.rule?.name === "remove" && (!strict || child.allowed))) report.projectedFields++;
    } else if (Array.isArray(output)) output.push(result);
    else output[key] = result;
  }
  if (strict && !root && !node?.allowed && Object.keys(output).length === 0) return removed;
  return output;
}

function run(config: Configuration, data: JsonValue, options: ApplyOptions, report?: MaskReport): JsonValue {
  const { limits, rules, allowed, strict } = config;
  const contextOptions = record(copy(options, new Budget(limits), "INVALID_CONTEXT"), "INVALID_CONTEXT");
  keys(contextOptions, ["context"], "INVALID_CONTEXT");
  const context = record(contextOptions.context === undefined ? {} : contextOptions.context, "INVALID_CONTEXT");
  if (!Object.values(context).every(scalar)) throw new MaskError("INVALID_CONTEXT");
  const value = copy(data, new Budget(limits), "UNSUPPORTED_INPUT");
  const root = plan();
  const counters = { work: 0, wildcards: 0 };
  for (const path of allowed) {
    locate(value, root, path, 0, limits, counters, node => { node.allowed = true; });
  }
  for (const rule of rules) {
    let matched: number;
    try {
      if (rule.check && !rule.check(context as MaskContext)) {
        if (report) report.skippedRules++;
        continue;
      }
      matched = locate(value, root, rule.path, 0, limits, counters, node => {
        if (!node.rule || node.rule.priority < rule.priority) node.rule = rule;
      });
      if (!matched && rule.required) throw new MaskError("MISSING_REQUIRED_FIELD");
    } catch (error) {
      if (!(error instanceof MaskError)) throw error;
      throw new MaskError(error.code, rule.index);
    }
    if (report) {
      report.rules[rule.index].matched = matched;
      report.rules[rule.index].status = matched ? "matched" : "unmatched";
      if (matched) report.matchedRules++;
      else report.unmatchedRules++;
    }
  }
  const result = render(value, root, strict, true, new Budget(limits), report);
  return copy(result, new Budget(limits), "INVALID_STRATEGY_RESULT");
}

function newReport(config: Configuration): MaskReport {
  return {
    policyId: config.id, policyVersion: config.version, defaultAction: config.strict ? "remove" : "preserve",
    matchedRules: 0, maskedFields: 0, removedFields: 0, projectedFields: 0, unmatchedRules: 0, skippedRules: 0,
    rules: config.rules.map(rule => ({ id: rule.id, strategy: rule.name, matched: 0, selected: 0, status: "skipped" })),
  };
}

export type PolicyValidation =
  | { valid: true; errors: [] }
  | { valid: false; errors: { code: MaskErrorCode; ruleIndex?: number; otherRuleIndex?: number }[] };

export function validatePolicy(policy: unknown, options: MaskerOptions = {}): PolicyValidation {
  try {
    compile(policy as MaskPolicy, options);
    return { valid: true, errors: [] };
  } catch (error) {
    if (!(error instanceof MaskError)) throw error;
    const { code, ruleIndex, otherRuleIndex } = error;
    return { valid: false, errors: [{ code,
      ...(ruleIndex === undefined ? {} : { ruleIndex }),
      ...(otherRuleIndex === undefined ? {} : { otherRuleIndex }) }] };
  }
}

export function compilePolicy(policy: MaskPolicy, options: MaskerOptions = {}): CompiledPolicy {
  const config = compile(policy, options);
  return Object.freeze({
    apply(data: JsonValue, options: ApplyOptions = {}): JsonValue {
      return run(config, data, options);
    },
    applyWithReport(data: JsonValue, options: ApplyOptions = {}): MaskResult {
      const report = newReport(config);
      return { data: run(config, data, options, report), report };
    },
  });
}

export const createMasker = compilePolicy;
export type OperationOptions = MaskerOptions & ApplyOptions;

function splitOptions(options: OperationOptions): [MaskerOptions, ApplyOptions] {
  const compileOptions: MaskerOptions = {};
  const applyOptions: ApplyOptions = {};
  for (const [key, value] of fields(options, "INVALID_POLICY")) {
    if (key === "limits") compileOptions.limits = value as Limits;
    else if (key === "strategies") compileOptions.strategies = value as Record<string, CustomStrategy>;
    else if (key === "context") applyOptions.context = value as MaskContext;
    else throw new MaskError("INVALID_POLICY");
  }
  return [compileOptions, applyOptions];
}

export function maskObject(data: JsonValue, policy: MaskPolicy, options: OperationOptions = {}): JsonValue {
  const [compileOptions, applyOptions] = splitOptions(options);
  return compilePolicy(policy, compileOptions).apply(data, applyOptions);
}

export function explainPolicy(policy: MaskPolicy, syntheticData: JsonValue, options: OperationOptions = {}): MaskReport {
  const [compileOptions, applyOptions] = splitOptions(options);
  return compilePolicy(policy, compileOptions).applyWithReport(syntheticData, applyOptions).report;
}
