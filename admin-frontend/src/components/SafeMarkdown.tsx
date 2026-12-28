import Markdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import css from './text.module.css'

const REMARK = [remarkGfm]
const COMPONENTS: Components = {
  // Liên kết tương đối trong tài liệu trỏ tới file của repo, không mở được từ đây
  a: ({ node: _node, href, children }) => /^https?:/.test(href ?? '')
    ? <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> : <span>{children}</span>,
}

/** Markdown + bảng GFM. Không bật HTML thô và bỏ ảnh. `keepBreaks`: giữ từng lần xuống dòng như trong văn bản chunk. */
export function SafeMarkdown({ text, keepBreaks }: { text: string; keepBreaks?: boolean }) {
  return (
    <div className={`${css.markdown} ${keepBreaks ? css.breaks : ''}`}>
      <Markdown remarkPlugins={REMARK} components={COMPONENTS} disallowedElements={['img']}>{text}</Markdown>
    </div>
  )
}
