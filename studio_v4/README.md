# DANHVERSE Cloud Studio V4.0 — bản thử nghiệm không API key

Giữ nguyên pipeline Azure/Pexels cũ. V4 dùng VieNeu-TTS v3 Turbo (giọng preset Minh Đức, ONNX FP32 CPU), Faster-Whisper small CPU, Wikimedia Commons, NASA Image and Video Library và FFmpeg. Không tải API key, không clone giọng, không đăng Facebook, không chạy lịch định kỳ. Mô hình được tải công khai ở lần chạy đầu tiên. Không phải video AI tạo sinh.

## Kiểm thử
- Workflow V4 tự chạy smoke test khi file workflow được push. Thử tạo lời đọc thật, nhận dạng lại lời nói, ghép test pattern bằng FFmpeg và truy vấn hai catalog. Test pattern không phải video đăng. Không lưu artifact cho smoke.
- Mở Actions > DANHVERSE V4 - no-key preview > Run workflow, chọn preview để dựng thử video 45–60 giây; chỉ chạy trên repository công khai, runner tiêu chuẩn Linux, giới hạn 20 phút, một job tại một thời điểm. Artifact preview chỉ tải lên khi nhỏ hơn 60 MB, giữ 1 ngày. Kiểm tra hạn mức lưu trữ trước khi chạy preview. Không dùng cho nội dung riêng tư.
- Nguồn footage: chỉ chọn clip Commons có metadata giấy phép PD/CC0/CC BY 3.0 hoặc 4.0 và không có Restrictions; vẫn cần kiểm tra trang nguồn, quyền hình ảnh/nhãn hiệu, tác giả và ghi công trong credits.json. NASA chỉ tìm ứng viên để kiểm tra riêng, chưa tải hoặc đưa footage NASA trực tiếp vào video; một số clip NASA trên Commons có thể được dùng nếu đáp ứng điều kiện. Không coi mọi tài nguyên NASA là miễn phí thương mại.
- Nếu không tìm đủ cảnh chuyển động khác nhau, sai thời lượng, hoặc điểm so khớp transcript thấp, dừng và không thay bằng slide/giọng máy. Whisper tạo phụ đề theo timestamps nhận dạng thực tế; tỷ lệ khớp chỉ là chỉ báo kỹ thuật, không thay thế nghe/kiểm tra.
- Kiểm tra preview.mp4, captions.srt và credits.json trước khi đăng. Chưa có nhạc nền, chưa có khâu duyệt tự động chất lượng điện ảnh, chưa tích hợp R2/Metricool hay lịch render hằng ngày.

## Nguồn và giấy phép
- VieNeu-TTS: https://github.com/pnnbao97/VieNeu-TTS và https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo (Apache 2.0; giữ thông tin ghi công).
- Faster Whisper: https://github.com/SYSTRAN/faster-whisper
- Wikimedia: https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia
- NASA: https://www.nasa.gov/nasa-brand-center/images-and-media/
- GitHub Actions: https://docs.github.com/en/billing/concepts/product-billing/github-actions
