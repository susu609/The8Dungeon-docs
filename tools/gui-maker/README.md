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


## Character Creation V2 (design preview)

Bản V2 nằm trong repo docs, không thay thế CharacterScreen của mod chính.
GuiMaker vẫn đọc, băm và biên dịch CharacterScreen/CharacterClass từ checkout mod,
nhưng render fixture Java CharacterCreationV2 riêng khi dùng --screen character-v2.
Đây là thiết kế thử nghiệm, không phải ảnh chụp screen hiện hành.

```bash
python3 -B tools/gui-maker/render.py \
  --mod /workspace/The8Dungeon \
  --client /workspace/.the8-tools/minecraft/1.20.1-client.jar \
  --jdk-bin /workspace/.the8-tools/jdk17/bin \
  --screen character-v2 --tab equipment --class classless \
  --select sword,bread,torch,healthy,weak \
  --width 480 --height 270 --scale 2 \
  --output /workspace/shared/character-v2
```

- --tab: class, equipment, traits hoặc review.
- --class: classless hoặc rogue.
- --select: danh sách id phân cách bằng dấu phẩy (sword, wood_sword, bread,
  torch, armor, strong, healthy, quick, lucky, night, weak, frail, slow, unlucky, glutton).
- --scroll: vị trí cuộn tính bằng pixel GUI.
- --mouse X Y: hover theo tọa độ GUI. Không chạy callback hay nhận tương tác thực.
- Output: character-creation-v2.png và manifest.json. Kích thước mặc định 960x540.
  Manifest phân biệt fixture với screen hiện tại, ghi trạng thái, hash Java và renderer,
  texture, model JSON, font và asset mod nếu được dùng. Classless và các trait là dữ liệu demo.
- --screen character (mặc định) giữ đường render CharacterScreen cũ.

### API hỗ trợ mới

| API | Phạm vi |
| --- | --- |
| Component.literal | Chuỗi đơn dòng, glyph bitmap |
| GuiGraphics.fill | ARGB, rectangle |
| GuiGraphics.blit | ResourceLocation, UV và kích thước đích, nearest-neighbor |
| enableScissor / disableScissor | Vùng cắt lồng nhau |
| renderItem | 5 vanilla item đã khai báo; đọc model item/generated hoặc item/handheld và layer texture trực tiếp |
| renderItemDecorations | Số lượng stack |
| State injection | Tab, class, lựa chọn, scroll và hover |

Mod texture được đọc trong src/main/resources/assets/<namespace>/textures của checkout;
Minecraft texture, model và font lấy từ JAR đã kiểm tra SHA-1. Không thay thế asset thiếu.
Preview Steve sử dụng UV mặt trước của skin mặc định (2D), không phải model 3D.
Không hỗ trợ renderEntityInInventoryFollowsMouse, PoseStack, arbitrary baked models,
shield 3D, Forge item registry, glint, arbitrary tint hoặc custom font providers.
Không có dagger trong fixture vì chưa xác nhận asset; dùng Wooden Sword thay thế.
So sánh pixel với Forge client vẫn cần làm riêng. Không cần runClient để tạo PNG.

### Kiểm thử

```bash
python3 -B -m unittest discover -s tools/gui-maker -p 'test_*.py'
```

Bài kiểm thử primitive sử dụng ảnh tổng hợp chỉ để kiểm tra thuật toán, không dùng làm
asset của ảnh demo. Kiểm thử tích hợp: chạy lệnh render trên cho cả bốn tab và chạy lại
screen mặc định với JAR thật. Kiểm tra manifest, kích thước và lỗi texture/glyph thiếu.
