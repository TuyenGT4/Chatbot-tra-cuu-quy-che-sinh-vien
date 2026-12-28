/** Cùng quy tắc nhận diện trích dẫn với _CITATION_RE ở query_rewrite.py: [Số QĐ - Điều/Khoản]. */
const CITATION = /(\[[^[\]\n]*(?:\/|Điều|Khoản)[^[\]\n]*\])/

export const splitCitations = (text: string): string[] => text.split(CITATION).filter(Boolean)
export const isCitation = (part: string): boolean => part.startsWith('[') && CITATION.test(part)

interface Node {
  type: string
  value?: string
  tagName?: string
  properties?: object
  children?: Node[]
}

/** Plugin rehype: bọc từng trích dẫn trong thẻ <mark> để tô thành chip, bỏ qua đoạn mã. */
export function rehypeCitations() {
  const visit = (node: Node): void => {
    if (!node.children || node.tagName === 'code') return
    node.children = node.children.flatMap((child) => {
      if (child.type !== 'text' || !child.value) {
        visit(child)
        return [child]
      }
      return splitCitations(child.value).map((part): Node =>
        isCitation(part)
          ? { type: 'element', tagName: 'mark', properties: {}, children: [{ type: 'text', value: part.slice(1, -1) }] }
          : { type: 'text', value: part },
      )
    })
  }
  return visit
}
