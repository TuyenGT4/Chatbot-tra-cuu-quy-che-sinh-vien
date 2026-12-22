import styles from './Suggestions.module.css'

// Cùng danh sách EXAMPLE_QUESTIONS của ui/chat_app.py; câu trả lời luôn lấy từ API.
const QUESTIONS = [
  'Điểm chữ B+ quy đổi sang thang điểm 4 là bao nhiêu?',
  'Điều kiện để được xét học bổng khuyến khích học tập (KKHT) là gì?',
  'Sinh viên phải mặc đồng phục trong những trường hợp nào?',
  'Kết quả rèn luyện được xếp loại thế nào theo thang điểm?',
]

export function Suggestions({ onPick }: { onPick: (question: string) => void }) {
  return (
    <div className={styles.wrap}>
      <h2>Xin chào!</h2>
      <p>Hãy hỏi về đào tạo, học vụ, rèn luyện, học bổng, học phí… Một số câu hỏi gợi ý:</p>
      <ul>
        {QUESTIONS.map((q) => (
          <li key={q}><button onClick={() => onPick(q)}>{q}</button></li>
        ))}
      </ul>
    </div>
  )
}
