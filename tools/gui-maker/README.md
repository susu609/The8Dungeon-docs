# GuiMaker

Tạo preview ngoại tuyến của màn chọn nghề từ Java và tài nguyên thật. GuiMaker biên dịch và chạy `CharacterScreen.java` và `CharacterClass.java` trong checkout mod qua một lớp API ghi lệnh vẽ. Vị trí, thứ tự vẽ và key dịch lấy từ trace của Java. Pillow ghép nền, texture nút và glyph bitmap từ client JAR Minecraft Java 1.20.1. JAR và texture được đọc cục bộ.

## Chạy demo

Cần Python 3.11+, Pillow, Git, JDK 17 và client JAR 1.20.1. Chỉ chạy với checkout mod đáng tin cậy vì công cụ thực thi Java từ checkout. Trước mỗi demo, đọc `AGENTS.md` và hướng dẫn đọc repo trong mod chính. Chạy từ gốc repo docs.

```bash
python3 -B tools/gui-maker/render.py \
  --mod /workspace/The8Dungeon \
  --client /workspace/.the8-tools/minecraft/1.20.1-client.jar \
  --jdk-bin /workspace/.the8-tools/jdk17/bin \
  --output /workspace/shared/the8-gui-maker
```

Có thể đặt `--width`, `--height` theo tọa độ GUI, `--scale` theo số pixel đầu ra trên mỗi pixel GUI và `--mouse X Y` để xem trạng thái hover. Dùng `--time-ms` để chọn thời điểm cố định cho nhãn cuộn. Kết quả gồm `character-screen.png` và `manifest.json` với commit, checksum Java và asset, key dịch thiếu và các lệnh Java đã thực thi.

## Phạm vi đối chiếu

Bản đầu hỗ trợ `CharacterScreen` khi mở từ menu, ngôn ngữ `en_us`, class mặc định và con trỏ có thể đặt. Các key dịch thiếu hiện dưới dạng key gốc. Widget trong lớp ghi lệnh ghi bố cục, hover, active và focus do screen thiết lập. Renderer áp dụng ba hàng texture của `AbstractButton`, nine-slice và vùng cắt nhãn của `AbstractWidget`. Forge runtime, callback, resource pack tùy chỉnh, font fallback ngoài bitmap, và điều hướng focus bằng bàn phím cần kiểm chứng riêng. Để xác nhận khớp từng pixel, so sánh với ảnh chụp Forge client cùng GUI Scale, kích thước và trạng thái. Khi Java gọi API ngoài phạm vi lớp ghi lệnh, cập nhật lớp ghi lệnh theo nguồn trước khi dựng lại.
