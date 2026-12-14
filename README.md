# Agent tư vấn đầu tư bất động sản: kết hợp 3 loại MCP server

Agent tư vấn mua chung cư cho thuê tại **TP.HCM và Hà Nội**, kết hợp **ba MCP server** trong cùng một agent:
- **Trí nhớ dài hạn**: nhớ khách hàng và các phát hiện qua nhiều lượt
- **Dữ liệu tài chính Việt Nam**: tỷ giá Vietcombank, giá vàng SJC, dữ liệu BĐS, tính ROI cho thuê
- **Tìm kiếm web**: tin tức, xu hướng thị trường mới nhất

Xây bằng **OpenAI Agents SDK** + **MCP**, chạy **miễn phí, không cần API key nào**: model **Qwen3 14B** qua **Ollama** trên GPU Kaggle, tìm kiếm bằng **DuckDuckGo**.

---

## Nội dung thư mục

| File | Vai trò |
|---|---|
| `mcp_real_estate_advisor.ipynb` | Notebook chính |
| `dulieu_vn.py` | Business logic: gọi API Vietcombank, SJC; dữ liệu BĐS (SQLite); tính ROI |
| `dulieu_vn_server.py` | MCP server dữ liệu Việt Nam: 7 tool + 1 resource |
| `search_server.py` | MCP server tìm kiếm web (DuckDuckGo, không cần key): tool `search`, `fetch_content` |

Notebook tự tạo lại 3 file `.py` bằng `%%writefile`, nên trên Kaggle **chỉ cần import notebook**.

---

## Ba loại MCP server

```
                         ┌── mcp-memory-libsql   (local, lưu file SQLite)      → trí nhớ dài hạn
Agent ── MCP (stdio) ────┼── dulieu_vn_server.py (local, gọi API Việt Nam)     → tỷ giá, vàng, BĐS, ROI
                         └── search_server.py    (local, gọi công cụ tìm kiếm) → tin tức thị trường
```

| Loại | Server | Dữ liệu nằm ở | Ví dụ dùng |
|---|---|---|---|
| **Local hoàn toàn** | `mcp-memory-libsql` (npm, chạy bằng `npx`) | File `memory/bds.db` | Nhớ "chị Thanh Tâm, 30 tuổi, ngân sách 4 tỷ, thích Quận 7" |
| **Local, gọi API ngoài** | `dulieu_vn_server.py` (tự viết) | API Vietcombank, SJC + SQLite `bds_market.db` | Tỷ giá USD hôm nay; ROI căn 68m² ở Quận 7 |
| **Tìm kiếm web** | `search_server.py` (tự viết) | Công cụ tìm kiếm DuckDuckGo | "xu hướng đầu tư chung cư HCM 2026" |

### Tool của từng server

| Server | Tool |
|---|---|
| memory | `create_entities`, `search_nodes`, `read_graph`, `create_relations`, `delete_entity`, `delete_relation` |
| dữ liệu VN | `ty_gia_ngoai_te`, `so_sanh_nhieu_ngoai_te`, `gia_vang_hom_nay`, `tat_ca_loai_vang`, `tim_nha_dat`, `thong_ke_gia_thi_truong`, `tinh_roi_dau_tu` |
| tìm kiếm | `search`, `fetch_content` |

---

## Nguyên tắc khi MCP server gọi API bên ngoài

Cả `dulieu_vn.py` và `search_server.py` đều áp dụng:

| Nguyên tắc | Cách làm trong code |
|---|---|
| **Luôn đặt timeout** | `httpx.Client(timeout=TIMEOUT)`, để một API chậm không làm treo cả agent |
| **Bắt lỗi, trả về thông báo rõ ràng** | Lỗi được trả thành `{"loi": "..."}` hoặc chuỗi mô tả. Server không sập, agent biết chuyện gì xảy ra và báo lại người dùng |
| **Không bịa dữ liệu khi API lỗi** | Tỷ giá và giá vàng không có dữ liệu giả dự phòng; lỗi thì báo lỗi |
| **Cache** | `@lru_cache` theo ngày, nên gọi nhiều lần trong ngày chỉ tốn một request |
| **Giới hạn độ dài kết quả** | `fetch_content` cắt ở `max_length` để không làm tràn context của model |

---

## Cấu trúc notebook

| Phần | Nội dung |
|---|---|
| **Thiết lập môi trường** | Cài thư viện, Node.js, Ollama, `qwen3:14b`; tạo 3 file `.py` |
| Khai báo 3 server | Tham số khởi động cho memory, dữ liệu VN, tìm kiếm |
| Agent có trí nhớ | Lượt 1: khách giới thiệu bản thân. Lượt 2: agent tự tra memory để nhớ lại |
| Dữ liệu tài chính | Liệt kê tool; agent trả lời tỷ giá, giá vàng, quy đổi 1.000 USD |
| Dữ liệu BĐS | Gọi thẳng Python: thống kê giá, tìm căn dưới 4 tỷ, tính ROI |
| Tìm kiếm web | Agent tìm xu hướng BĐS tháng này, tóm tắt 3 điểm |
| **Project** | Một agent dùng **cả 3 server** để làm báo cáo đầu tư 5 bước |

### Project: báo cáo đầu tư 5 bước

```
1. Bối cảnh vĩ mô     → tỷ giá USD                 → lưu memory
2. Khảo sát thị trường → chung cư < 4 tỷ HCM & HN   → lưu memory
3. Tính ROI top 3     → gross yield, thời gian hoàn vốn → lưu memory
4. Xu hướng thị trường → tìm tin tức mới nhất       → lưu memory
5. Báo cáo            → đọc lại memory → TOP PICK, NEXT BEST, rủi ro
```

Agent có thể gọi tool tới **40 lượt** (`max_turns=40`). Đây là phần nặng nhất của notebook.

### Agent có trí nhớ: vì sao prompt phải "ép" tra memory

Model có xu hướng trả lời ngay hoặc hỏi lại người dùng, thay vì tự tra trí nhớ. Prompt của agent vì vậy có **quy trình bắt buộc**: luôn gọi `search_nodes` trước khi trả lời, và không được nói "Vui lòng cung cấp thông tin" khi chưa tìm trong memory.

---

## Hướng dẫn chạy trên Kaggle

1. Vào [kaggle.com/code](https://www.kaggle.com/code), chọn **New Notebook**, rồi **File → Import Notebook** và chọn `mcp_real_estate_advisor.ipynb`.
2. Ở panel bên phải, mục **Settings**:
   - **Accelerator**: `GPU T4 x2`
   - **Internet**: `On`
3. Bấm **Run All**, hoặc **Save Version → Save & Run All (Commit)** để chạy nền rồi quay lại xem sau.

> ⏳ Cài đặt và tải model mất khoảng 10 phút. Riêng project cuối có thể chạy **10–30 phút** vì agent gọi tool nhiều lượt và Qwen3 "suy nghĩ" trước mỗi lượt. Cell không in gì cho tới khi xong. **Đừng bấm Cancel Run.**

---

## Lưu ý về dữ liệu

| Nguồn | Tình trạng | Ảnh hưởng |
|---|---|---|
| Tỷ giá **Vietcombank** | Hoạt động | Số liệu thật |
| Giá vàng **SJC** | API trả `403 Forbidden` (SJC chặn truy cập tự động) | Agent sẽ báo không lấy được giá vàng. Đây là hành vi đúng: không bịa số |
| **BĐS** | Dữ liệu mẫu (seed data) trong SQLite `bds_market.db` | Dùng để minh hoạ; **không phải giá thị trường thật** |
| **Tìm kiếm web** | Hoạt động | Một số trang (ví dụ batdongsan.com.vn) chặn `fetch_content`; agent dùng phần tóm tắt trong kết quả tìm kiếm |

> Báo cáo do AI tạo dựa trên dữ liệu mẫu và kết quả tìm kiếm, **không phải lời khuyên đầu tư**.

---

## Xử lý lỗi thường gặp

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `'Tool' object has no attribute 'inputSchema'` / lỗi import `FastMCP` | Thư viện `mcp` bản 2.x đổi API | Notebook đã cài `"mcp<2"`; nếu vẫn lỗi: Restart session rồi Run All |
| `npx: command not found` | Chưa cài Node.js | Chạy lại cell cài Node.js |
| Timeout khi khởi động memory server | Lần đầu `npx` phải tải `mcp-memory-libsql` | Chạy lại cell; lần sau đã có cache |
| `ollama ps` hiện `CPU` | Chưa bật GPU | Settings → Accelerator → GPU T4 x2, rồi Restart session |
| Kết quả tìm kiếm "Lỗi tìm kiếm… Ratelimit" | Tìm quá nhiều lần liên tiếp | Đợi 1–2 phút rồi chạy lại |
| `MaxTurnsExceeded` | Agent chưa xong sau 40 lượt | Chạy lại; model nhỏ đôi khi đi vòng |
| Agent lượt 2 không nhớ khách | Agent không gọi `search_nodes` | Chạy lại cell; Qwen3 thường tuân theo quy trình tốt hơn Qwen2.5 |

### Ghi chú về code gốc (giữ nguyên, không sửa)

- Agent tài chính (`agent_tc`) định nghĩa `instructions_tc` nhưng **không truyền vào** `Agent(...)`, nên agent chạy không có system prompt. Muốn dùng thì thêm `instructions=instructions_tc,`.
- Prompt agent trí nhớ nhắc tool `add_observations`, nhưng `mcp-memory-libsql` **không có tool này**. Agent sẽ dùng `create_entities` để lưu thông tin.
- Dòng `os.makedirs("./memory", exist_ok=True)` trong code bị comment. Phần thiết lập môi trường đã tạo sẵn thư mục `memory/`.
