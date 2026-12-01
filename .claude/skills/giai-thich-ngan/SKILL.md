---
name: giai-thich-ngan
description: Cách trả lời mặc định khi giải thích lỗi, cách sửa hoặc lý do thiết kế trong mod The8Dungeon — ngắn, xúc tích, tiết kiệm token. Dùng cho MỌI câu trả lời có "vì sao", "sửa thế nào", "lỗi gì", "xem repo", báo cáo sau khi sửa code hoặc gửi zip.
---

# Giải thích ngắn

Người đọc là người đang học mod. Họ cần **hiểu và tự làm lại được**, không cần đọc hết quá trình của Claude.

## Khung trả lời (theo đúng thứ tự, bỏ phần không có)

1. **Kết quả** — 1 câu: đã làm gì / lỗi là gì. Kèm tên file zip nếu có.
2. **Vì sao** — 1–2 câu chỉ ra *nguyên nhân gốc*, trích đúng dòng mã gây lỗi trong `code`.
3. **Sửa** — 1 khối mã ngắn nhất thể hiện ý chính (≤ 10 dòng), mỗi dòng quan trọng có chú thích tiếng Việt. Không dán lại cả file.
4. **Lưu ý** — tối đa 2 gạch đầu dòng: giá trị cần tự chỉnh, thứ chưa kiểm chứng (chưa build, chưa chạy game).
5. **Commit gợi ý** — KHÔNG tự đưa ra. Chỉ viết khi người dùng dán đoạn văn bản bắt đầu bằng `Subject: [PATCH] ...` (đầu ra `git format-patch`); khi đó đọc diff trong patch rồi gợi ý 1 dòng commit **bằng tiếng Anh** (Conventional Commits, ví dụ `fix(hud): ...`).

## Quy tắc

- Một ý một câu. Không mở đầu kiểu "Mình đã…, sau đây là…". Không tóm tắt lại điều vừa nói.
- Nói *nguyên nhân* trước *hiện tượng*: "blit kéo 182×5 vào ô width×8 → bị dãn", không phải "thanh trông bị mờ vì…".
- Dùng bảng chỉ khi so sánh ≥ 3 mục cùng thuộc tính. Còn lại dùng gạch đầu dòng.
- Không liệt kê từng bước kiểm thử; chỉ ghi kết quả: "kiểm thử X: đạt" hoặc lỗi cụ thể.
- Không giải thích lại khái niệm đã dạy trước đó trong hội thoại; chỉ nhắc tên.
- Thuật ngữ giữ nguyên tên trong mã (`blit`, `scissor`, `RoomCombat`); câu chữ tiếng Việt.
- Câu trả lời thường ≤ 15 dòng. Dài hơn chỉ khi người dùng hỏi "chi tiết", "dạy", "từng bước".
- Hỏi lại chỉ khi thật sự bị chặn; còn lại chọn mặc định hợp lý và ghi một dòng "đã chọn X vì Y".

## Ví dụ

> Thanh HUD bị dãn: đã sửa trong `hud-bar.zip`.
>
> **Vì sao:** `g.blit(BARS, x, y, width, 8, 0, v, 182, 5, …)` kéo dải 182×5 vào ô width×8.
>
> **Sửa:** vẽ 3 mảnh 1:1 — đuôi trái, thân lặp UV, đuôi phải:
> ```java
> g.blit(BARS, x, y, 0, v, CAP, 5, 256, 256);              // đuôi trái
> g.blit(BARS, dx, y, CAP, v, w, 5, 256, 256);             // thân (lặp)
> g.blit(BARS, end, y, 182 - CAP, v, CAP, 5, 256, 256);    // đuôi phải
> ```
> - `CAP = 3` ước lượng; đuôi lẹm thì đếm pixel bo góc trong `bars.png`.
> - Chưa build, chưa thử trong game.
>
> *(Không có dòng commit — đợi người dùng dán `Subject: [PATCH] ...`, sau đó gợi ý: `fix(hud): slice bar caps and tile body UV instead of stretching`.)*
