import { Info, RotateCcw, TriangleAlert } from 'lucide-react'
import { memo } from 'react'
import Markdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { turnNotices, type Turn } from '../lib/turn'
import styles from './Answer.module.css'
import { Sources } from './Sources'
import { Waiting } from './Waiting'

const PLUGINS = [remarkGfm]
const COMPONENTS: Components = {
  table: ({ node: _node, ...props }) => <div className={styles.table}><table {...props} /></div>,
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
}

interface Props {
  turn: Turn
  onRetry?: () => void
}

export const Answer = memo(function Answer({ turn, onRetry }: Props) {
  if (turn.error) {
    return (
      <div className={`${styles.bubble} ${styles.error}`} role="alert">
        <p>{turn.error}</p>
        {onRetry && <button onClick={onRetry}><RotateCcw size={14} aria-hidden /> Gửi lại</button>}
      </div>
    )
  }
  return (
    <div className={styles.bubble} aria-busy={!turn.finished}>
      {turn.standaloneQuestion && <p className={styles.rewrite}>Câu hỏi được hiểu là: {turn.standaloneQuestion}</p>}
      {turn.text ? (
        <div className={`${styles.markdown} ${turn.finished ? '' : styles.typing}`}>
          {/* Không bật HTML thô và bỏ ảnh: nội dung do LLM sinh không được chèn mã hay tải tài nguyên ngoài */}
          <Markdown remarkPlugins={PLUGINS} components={COMPONENTS} disallowedElements={['img']}>{turn.text}</Markdown>
        </div>
      ) : (
        !turn.finished && <Waiting className={styles.waiting} />
      )}
      {turn.finished && turnNotices(turn).map((n) => (
        <div key={n.kind} className={`${styles.notice} ${styles[n.kind]}`} role="note">
          {n.kind === 'warning' ? <TriangleAlert size={17} aria-hidden /> : <Info size={17} aria-hidden />}
          <div>{n.lines.map((line) => <p key={line}>{line}</p>)}</div>
        </div>
      ))}
      <Sources sources={turn.sources} />
    </div>
  )
})
