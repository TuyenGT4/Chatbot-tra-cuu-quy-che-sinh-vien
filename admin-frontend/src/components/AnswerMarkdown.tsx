import Markdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { rehypeCitations } from '../lib/citations'
import css from './text.module.css'

const REMARK = [remarkGfm]
const REHYPE = [rehypeCitations]
const COMPONENTS: Components = {
  mark: ({ node: _node, ...props }) => <span className={css.cite} {...props} />,
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
}

/** Không bật HTML thô và bỏ ảnh: nội dung do LLM sinh không được chèn mã hay tải tài nguyên ngoài. */
export function AnswerMarkdown({ text }: { text: string }) {
  return (
    <div className={css.markdown}>
      <Markdown remarkPlugins={REMARK} rehypePlugins={REHYPE} components={COMPONENTS} disallowedElements={['img']}>{text}</Markdown>
    </div>
  )
}
