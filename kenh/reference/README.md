# Reference phong cách nhân vật

Người dùng gửi ngày 2026-12-28. Theo người dùng, đặc sắc của Rô Tới Chơi là: tóc 3D đa dạng nhiều màu, biểu cảm phong phú, quần áo sặc sỡ và thiết kế đẹp.

- `bieu-cam-1..3.png`: bảng 35 biểu cảm. Mắt tròn to nền trắng viền đen, mí cắt ngang, tròng đen nhỏ lại khi sợ, miệng nhỏ, thêm mồ hôi, má hồng, nước mắt, gân.
- `toc-1-12-kieu.webp`, `toc-2-24-kieu.webp`: kiểu tóc chia thành từng lọn nhọn, có mái, mai và gáy.

Chỉ học cách làm, tự vẽ lại bằng code. Hình là của tác giả khác và repo fork đang công khai, nên không commit các file hình này (xem `.gitignore`).
Không làm nhân vật giống Rô (tóc dựng cam nâu, dây chuyền vàng ngôi sao).

## Tóc kênh Bé Ry Nèee (youtube.com/@beryneee, xem ngày 2026-12-28, video "Tóc mới")

- Có vân sợi chạy theo chiều tóc, không phải khối một màu. Chân tóc tối, ngọn sáng, có dải bóng.
- Tóc phồng hơn đầu, mái che trán sát mắt, hai lọn mai dài ôm mặt.
- Lọn to nằm chồng nhau, tách nhọn ở đuôi. Không viền đen từng lọn.
- Có phụ kiện: kẹp ngôi sao, dây cột. Mỗi nhân vật một dáng tóc nhìn bóng là nhận ra.
- Áp dụng trong `hem-dep/src/hair.ts`. Không làm nhân vật nữ chính tóc hai chùm nâu đen áo hồng như Bé Ry.

- `chat-toc-hong.webp`: chất tóc cần hướng tới (người dùng gửi). Sợi mảnh chạy theo lọn, bóng dọc theo sợi, vài sợi tóc con bay ra. Không cần chi tiết bằng hình.

- `bob-re-lech.png`, `bob-mai-cup.webp`: tóc kiểu điêu khắc (người dùng gửi). Khối liền ôm tròn đầu, rãnh sâu chạy dọc lọn, lọn to nhỏ xen kẽ, đuôi cụp vào trong hoặc hất nhẹ, không lởm chởm.

- `toc-khoi-12-kieu.webp`: **hướng chốt cho tóc** (người dùng gửi sau cùng, thích vì đơn giản hơn). Ít lọn, lọn to, mặt trơn, khối rõ, đậm nhạt xen kẽ giữa các lọn, đuôi cong nhọn hất ra. Không vẽ sợi chi tiết.

- `toc-nan-5-kieu-3-mat.webp`, `toc-mang-to-3-mat.webp`: nặn đất sét, xem trước/bên/sau. Người dùng (2026-12-28): bản trước "thiếu đường cong tự nhiên của tóc"; duyệt hình khối xám trước, chưa tô màu; một số kiểu chỉ cần mảng to, không cần lọn.

- `bin-toc-la-FAH.webp` (tác giả ký tên FAH): ref người dùng chọn riêng cho tóc **Bin**. Ba cỡ lọn: mảng lá to có gờ giữa và cạnh vát sắc, lọn vừa chen giữa, sợi mảnh vắt ngang và lượn ra ngoài dáng tóc. Mái quét lệch, gáy xếp lớp như vảy lá. Học cấu trúc, không chép y nguyên; Bin giữ lọn lá trên đỉnh và màu xanh ngọc.
