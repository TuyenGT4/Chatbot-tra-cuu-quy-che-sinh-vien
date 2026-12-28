import type { PromptInfo, Prompts } from '../../api/types'

export interface RuleState { code: string; label: string; ok: boolean }
type Context = Pick<Prompts, 'refusal_message' | 'refusal_placeholder' | 'citation_marker' | 'max_chars'>

/** Kiểm ngay khi gõ, cùng luật với src/rag/generation/prompt_rules.py. Máy chủ kiểm lại khi lưu. */
export function checkRules(prompt: Pick<PromptInfo, 'prompt_key' | 'rules'>, content: string, ctx: Context): RuleState[] {
  const text = prompt.prompt_key === 'system_prompt' ? content.trim().replaceAll(ctx.refusal_placeholder, ctx.refusal_message) : content.trim()
  const checks: Record<string, boolean> = {
    not_empty: text !== '',
    length: [...content].length <= ctx.max_chars, // đếm ký tự như Python, không theo đơn vị UTF-16
    placeholder: !/\{\{[^{}]*\}\}/.test(text),
    refusal: text.includes(ctx.refusal_message),
    citation: text.includes(ctx.citation_marker),
  }
  // Luật mới của máy chủ mà giao diện chưa biết: không chặn ở đây, máy chủ sẽ trả lỗi
  return prompt.rules.map((r) => ({ ...r, ok: checks[r.code] ?? true }))
}
