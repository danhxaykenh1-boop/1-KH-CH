# DANHVERSE Cloud Studio — preview 0.1

Bản thử nghiệm tạo video dọc từ giọng Azure Neural tiếng Việt và footage Pexels. Không dùng eSpeak. Chưa xuất bản tự động, không tự chạy định kỳ, không đăng quảng cáo. Repository hiện công khai: không commit bí mật, dữ liệu khách hàng hoặc nội dung riêng tư.

## Thiết lập
1. Chỉ tạo Azure Speech F0 sau khi xác minh hạn mức và không phát sinh phí. Tạo Pexels API key và kiểm tra giấy phép thương mại. Không gửi khóa vào chat.
2. GitHub Settings > Secrets and variables > Actions: thêm repository secrets AZURE_SPEECH_KEY và PEXELS_API_KEY. Thêm variables AZURE_SPEECH_REGION (region thật) và ALLOW_FREE_PREVIEW=yes chỉ khi đã xác minh gói miễn phí và giới hạn chi phí. Mã không thể xác minh gói thực tế.
3. Actions > DANHVERSE Cloud Studio - manual preview > Run workflow (Ubuntu standard runner, timeout 20 phút). Nếu thành công, tải artifact danhverse-preview. Nếu lỗi, xem log; không thử lại liên tục.
4. Kiểm tra giọng Việt, footage, nguồn, phụ đề, độ dài và chất lượng trước khi đăng. Phụ đề canh theo đoạn, chưa theo từng từ. Không bảo đảm chất lượng điện ảnh.

Tài liệu: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech
https://www.pexels.com/api/documentation/
https://www.pexels.com/license/

Chưa tích hợp Cloudflare R2, Metricool, tạo storyboard tự động hoặc lịch render. Không đăng nếu thiếu quyền hoặc chất lượng không đạt. Không bật ALLOW_FREE_PREVIEW nếu chưa xác minh điều khoản và chi phí. Không lưu API key trong mã nguồn.
