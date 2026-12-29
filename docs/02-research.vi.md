# Tham khảo: usecase tương tự và cách đánh giá LLM

Chỉ ghi những gì đã đọc. "Nhà cung cấp tự công bố" nghĩa là số liệu chưa được bên thứ ba kiểm chứng.

## 1. Usecase tương tự

### Amazon Treasury: mở tài khoản ngân hàng (AWS blog, 15/12/2026) - gần bài mình nhất
https://aws.amazon.com/blogs/machine-learning/build-human-in-the-loop-multi-agent-workflows-with-amazon-bedrock-agentcore/
- Vấn đề giống: ngân hàng trả lời qua email, người phải đọc từng thư, không có lịch sử chung.
- AI đọc thư và ghi trạng thái. AI không tự đẩy quy trình đi tiếp, code làm việc đó.
- Thư chỉ báo "đã nhận" thì việc vẫn mở. Thư không rõ ý thì chuyển cho người.
- Người duyệt các hành động không đảo ngược được. Ranh giới đặt theo mức thiệt hại khi sai.
- Việc giống nhau mỗi lần (điều phối, chuyển bước) để trong code.
- Code điền dữ liệu cá nhân, không đưa qua model.

### JPMorgan AMP: xử lý email nghiệp vụ (ACL 2025)
https://aclanthology.org/2025.acl-industry.57.pdf
- Chạy production hơn một năm, hàng nghìn email mỗi ngày, vẫn có bước người kiểm tra.
- Đo cả việc người dùng có dùng bản nháp không: 67,5% bản nháp được dùng.
- Hạn chế họ nêu: lỗi ở bước đầu kéo theo lỗi ở bước sau.

### OSTTRA: margin call qua email (nhà cung cấp tự công bố)
https://osttra.com/case_studies/margin-call-ai-email-automation/
- Tự nối reply với hành động gốc, AI tóm tắt "Agreed" / "Disputed".
- Thư gốc hiện ngay cạnh kết quả AI; người xác nhận trước khi ghi nhận.

### BootLabs: phân loại email ngân hàng (nhà cung cấp tự công bố)
https://bootlabstech.com/cs-bank-email-agent
- Người duyệt trước khi gửi là điều kiện bắt buộc. Phần người sửa được dùng để cải thiện hệ thống.

### SaaScada: chỉ thị đáo hạn tiền gửi (nhà cung cấp tự công bố)
https://saascada.com/insights/streamlining-bau-processes/
- Cách khác hẳn: khách chọn sẵn phương án trong app, không cần ai đọc chữ tự do.

### Euronext: corporate events (tài liệu hướng dẫn, mới đọc phần trích)
https://www.euronext.com/sites/default/files/2026-01/20260126%20Corporate%20Events%20Services%20User%20Guide%20-%20Corporate%20Events%20Service_V04_Trackchange.pdf
- Nhắc lại 48 giờ và 24 giờ trước hạn cho phần chưa có chỉ thị. Kiểm tra người gửi, hạn và chỉ thị trùng.

## 2. ByteByteGo về LLM evaluation

- A Guide to LLM Evals: https://blog.bytebytego.com/p/a-guide-to-llm-evals
  Định nghĩa "tốt" trước. Bắt đầu với 50 đến 100 ví dụ. Chạy nhiều lần vì kết quả thay đổi. Ghi phiên bản model, prompt và bộ test.
- LLMs as a Judge: https://blog.bytebytego.com/p/llms-as-a-judge-how-to-know-if-your
  Quyền, tính toán, database vẫn dùng test thường. Nhãn phân loại thì so khớp chính xác. Bộ test cần ca mơ hồ, ca thiếu thông tin, ca chèn lệnh, ca biên. Tách bộ phát triển và bộ giữ riêng.
- Evals for AI Engineers (trích sách): https://blog.bytebytego.com/p/evals-for-ai-engineers
  Ba khoảng cách: chưa hiểu dữ liệu, prompt chưa nói đủ, model không làm theo đều. Vòng lặp: Analyze, Measure, Improve.
- How Uber Evaluates (mới đọc một phần): https://blog.bytebytego.com/p/how-uber-evaluates-a-million-agentic
  Đặt tiêu chí trước khi test. Lỗi gặp thật được biến thành test mới.

## 3. Áp dụng vào bài này

| Bài học | Thay đổi |
|---|---|
| Thư "đã nhận" không phải câu trả lời (Amazon) | Thêm loại reply `acknowledged`: việc vẫn mở |
| Hiện thư gốc cạnh kết quả AI (OSTTRA) | Màn hình xem reply luôn có nguyên văn |
| Giữ dữ liệu cá nhân ngoài model (Amazon) | File gửi Quick chỉ có mã giao dịch, mã tin nhắn, nội dung; không có tên khách |
| Tách bộ phát triển và bộ giữ riêng | Khoảng 12 reply để chỉnh prompt, 12 reply giữ riêng, chỉ chấm sau khi chốt prompt |
| Kết quả thay đổi giữa các lần chạy | Chạy bộ giữ riêng 3 lần, báo cả ca không ổn định |
| Nhãn cố định thì so khớp chính xác | Không dùng LLM judge |
| Đo người có chấp nhận kết quả không (JPMorgan) | Chỉ số đề xuất cho pilot: tỷ lệ kết quả bị người sửa |

24 reply ít hơn mức 50 đến 100 mà ByteByteGo gợi ý. Đây là giới hạn do 4 giờ, phải nói rõ. Kết quả chỉ cho thấy cách làm, không chứng minh độ chính xác.

## 4. Cách chấm Quick

1. Điều kiện cứng: 0 reply mơ hồ bị hiện thành kế hoạch rõ. Vi phạm một ca là không đạt.
2. Đúng loại: so khớp chính xác với nhãn đặt trước, báo theo từng loại, không chỉ một con số tổng.
3. Câu trích có trong tin nhắn gốc: code kiểm.
4. Ổn định: 3 lần chạy có cùng kết quả không.
5. Tỷ lệ phải chuyển người xem: càng thấp càng đỡ việc, nhưng không được đổi lấy điều kiện 1.

## 5. Câu hỏi nên đặt cho khách

Có cần AI đọc chữ tự do không? Nếu sales bấm chọn Repayment / Renewal / Need more time, phần lớn sự mơ hồ biến mất. AI chỉ còn cần cho phần ghi chú và email cũ. Đề yêu cầu xử lý free text nên demo vẫn làm, nhưng đây là phương án rẻ hơn đáng nêu trước pilot.
