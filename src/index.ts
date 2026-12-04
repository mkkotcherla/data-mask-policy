export {
  MaskError, compilePolicy, createMasker, explainPolicy, maskAccount, maskCard, maskEmail, maskIP,
  maskIdentifier, maskName, maskObject, maskPhone, maskString, redact, validatePolicy,
} from "./core.cjs";

export type {
  ApplyOptions, CompiledPolicy, CustomStrategy, JsonScalar, JsonValue, Limits, MaskCondition,
  MaskContext, MaskErrorCode, MaskPolicy, MaskReport, MaskResult, MaskRule, MaskStrategy,
  MaskStrategyOptions, Masker, MaskerOptions, OperationOptions, PolicyValidation,
} from "./core.cjs";
