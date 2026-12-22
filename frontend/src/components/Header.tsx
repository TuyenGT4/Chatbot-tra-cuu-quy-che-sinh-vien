import { GraduationCap, SquarePen, X } from 'lucide-react'
import styles from './Header.module.css'

interface Props {
  title: string
  online: boolean | null
  onNewChat: () => void
  onClose?: () => void
}

const STATUS = { checking: 'Đang kết nối…', on: 'Sẵn sàng', off: 'Máy chủ chưa sẵn sàng' }

export function Header({ title, online, onNewChat, onClose }: Props) {
  const status = online === null ? 'checking' : online ? 'on' : 'off'
  return (
    <header className={styles.header}>
      <GraduationCap size={24} aria-hidden />
      <div className={styles.titles}>
        <h1>{title}</h1>
        <p><span className={`${styles.dot} ${styles[status]}`} />{STATUS[status]}</p>
      </div>
      <button className={styles.icon} onClick={onNewChat} title="Cuộc trò chuyện mới" aria-label="Cuộc trò chuyện mới">
        <SquarePen size={19} aria-hidden />
      </button>
      {onClose && (
        <button className={styles.icon} onClick={onClose} title="Đóng" aria-label="Đóng khung chat">
          <X size={21} aria-hidden />
        </button>
      )}
    </header>
  )
}
