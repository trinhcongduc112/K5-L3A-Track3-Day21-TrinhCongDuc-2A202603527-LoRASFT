# LAB 21 · Báo cáo (1 trang)

Nhóm: Trịnh Công Đức (cá nhân, 2A202603527) · Máy: Colab T4 · Adapter: live do nhóm train
Đường: LogiX · Model: Qwen/Qwen3-0.6B
Repo: K5-L3A-Track3-Day21-TrinhCongDuc-2A202603527-LoRASFT · Thành viên và đóng góp: xem `TEAM.md`
Link adapter / GGUF: Google Drive https://drive.google.com/drive/folders/13fQZhP5owHw3WeGAFxOd8j_ky64OCPB0 (adapter chính `adapters/n21-lora`, adapter bonus `adapters/<tên>`, GGUF `gguf/`) · Công cụ AI đã dùng: Claude Code (đọc đề, viết `tools/bonus_eval.py`, `tools/summarize.py`, `tools/assemble_compare.py`, notebook `notebooks/Lab21_full_run.ipynb`, soạn nháp báo cáo). Mọi con số lấy từ `results/`.

## 1 · Mask audit
Chỉ quyết định cuối của dòng mang loss: `<tool_call>…</tool_call><|im_end|>`, chiếm 37 / 1194 token (3.1%) của row mẫu A-0002, quyết định 3/4 (`results/mask_audit.json`). System prompt, luật, schema tool, câu của user, các lượt assistant trước đó và mọi tool result đều là context, không mang loss. Tool result là output của database, không phải của model. Nếu tính loss lên nó, model sẽ học tự bịa observation thay vì gọi tool. Mode `all-assistant` tính loss trên 106 token, còn `everything` trên cả 1194 token: phần lớn gradient khi đó đi vào việc chép lại prompt và observation. Render cả trajectory một lần thì chỉ 1/4 lượt có prompt inference là prefix của text train (template Qwen3 chỉ chèn `<think></think>` rỗng ở lượt cuối), nên phải tách mỗi quyết định thành một row.

## 2 · Train
Config: r=16, α=32, dropout 0.05, all-linear (q/k/v/o/gate/up/down), lr 2e-4 cosine, warmup 10, 1 epoch = 130 step, effective batch 8, max_length 1536, seed 21, fp16 trên T4 · rows: 1040 (pool 1,058 trajectory → 782 PASS sau lọc verdict → 727 sau khử trùng, chỉ contract tool, mỗi quyết định một row, tách theo `task_id`, dev không vào train), 34,400 / 1,118,648 token mang loss (3.1%) · trainable params: 10,092,544 · thời gian: 11.4 phút (`results/train_meta.json`).
Loss giảm từ 0.6448 (step 5) xuống 0.004 (step 130), thấp nhất 0.0009. Loss gần 0 chỉ cho biết model chép lại rất tốt các quyết định trong trajectory train (vốn có format lặp lại). Nó không cho biết model có gọi đúng tool, đúng thứ tự trên task dev chưa thấy hay không, nên chúng tôi không dùng loss để chọn hay đánh giá adapter: §3 mới trả lời câu đó.

## 3 · Base vs adapted trên cùng dev task IDs (k = 3)

30 task dev đầu tiên mỗi contract (A-0019 … A-0188, B-0005 … B-0272), k = 3, temperature 0.7, mọi run đều live. Base được thử zero-shot và few-shot (4 trajectory mẫu đặt thành các lượt chat thật) và giữ prompt tốt nhất. Lần chạy `steps/3_compare.py` trên đủ 60 task bị CUDA OOM ở run base·few (batch 16, T4), không kịp chạy lại trước deadline. Các file của bước 3 vì vậy được ghép bằng `tools/assemble_compare.py` từ `results/bonus/{base,main}`: cùng hàm `labkit.evaluate.run`, cùng prompt, không chấm lại hay sửa số nào. Many-shot không chạy.

| | prompt | pass^k | pass^1 | tokens / solved | prompt tok / call |
|---|---|---|---|---|---|
| base (prompt tốt nhất) | few | 0.33 | 0.37 | 10,985 | 1,921 |
| base | zero | 0.17 | 0.22 | 8,066 | 948 |
| adapted | zero | 0.97 | 0.98 | 2,996 | 1,030 |
| regression: contract còn lại (SQL, few-shot) | base → adapted | 0.10 → 0.33 (Δ +0.23) | 0.19 → 0.36 | 2,671 → 1,450 | |

Kết luận: trên contract tool-call, adapter LoRA (prompt zero) thắng prompt mạnh nhất của base (few-shot) rất xa: pass^k 0.97 so với 0.33, tức 29/30 task đúng cả 3 lượt so với 10/30. Chi phí cho mỗi task giải được giảm khoảng 3.7 lần (2,996 so với 10,985 token), vì không cần đặt ví dụ vào prompt (1,030 so với 1,921 token mỗi call) và hầu như không phải trả token cho lượt hỏng. Đổi lại là 11.4 phút train trên T4 và một adapter phải quản lý. Trên SQL, contract không được train, chúng tôi không thấy regression: pass^k tăng từ 0.10 lên 0.33. Phần lớn mức tăng đến từ format: base vi phạm "đúng một khối ```sql```" ở 32/90 lượt (format 0.64), còn adapted có format 1.00, nên đây là adapter làm model trả lời gọn và đúng khuôn hơn chứ không chắc là viết SQL giỏi hơn.

## 4 · Export
merge (W + α/r·BA) → GGUF f16 → `llama-quantize` Q4_K_M → `llama-server --jinja` (llama.cpp b12977), có gửi `enable_thinking=false`. Chạy lại trên **5** task dev tool-call đầu tiên (A-0019, A-0021, A-0022, A-0035, A-0036), k = 3. Lý do chỉ 5 task: tài khoản Colab hết hạn mức GPU, nên bước export chạy trên CPU 2 nhân. Q8_0 không chạy.

| file | MB | pass^k | pass^1 | tokens / solved |
|---|---|---|---|---|
| trước export (HF, cùng 5 task) | — | 1.00 | 1.00 | — |
| n21-f16.gguf | 1198.2 | 1.00 | 1.00 | 2,744 |
| n21-Q4_K_M.gguf | 396.7 | 1.00 | 1.00 | 2,744 |

Trên 5 task này, export không làm mất điểm: cả f16 lẫn Q4_K_M (nhỏ hơn 3 lần) đều giải đúng cả 15 lượt, format 1.00. Chat template nằm trong GGUF (`template_in_gguf: true`, 4,168 ký tự), và llama-server dùng chính template đó với `--jinja`. Tuy vậy, 5 task là quá ít để khẳng định Q4_K_M không làm giảm chất lượng: phép đo chỉ cho thấy export không hỏng (template, tokenizer, format tool-call vẫn đúng).

## 5 · Điều chúng tôi chưa chắc
- **Ít task:** chỉ 30 task dev mỗi contract thay vì 60 (xem §3), export chỉ 5 task (xem §4). Một task bằng 0.033 pass^k, nên các chênh lệch dưới ~0.1 (2–3 task) là nhiễu. Run base·zero trên đủ 60 task trước khi OOM cho pass^k 0.08 (`results/full60/base-tool-zero-60tasks.json`), thấp hơn 0.17 trên 30 task đầu: nửa đầu dev có thể dễ hơn nửa sau.
- **k = 3, temperature 0.7, một seed train (21):** chạy lại sẽ lệch vài task. Chúng tôi không có khoảng tin cậy.
- **Trần điểm:** adapter gần như giải hết 30 task tool-call, nên bảng bonus không phân biệt được các cấu hình trên contract này.
- **Ghép kết quả:** file bước 3 được ghép từ run bonus (§3) chứ không phải từ một lần gọi `3_compare.py`. Mọi run đều có trường `source` và `trials` để tính lại.
- **Checker:** pass phụ thuộc checker v3. Kết quả SQL được so theo tập kết quả, nên SQL sai mà ra cùng tập kết quả trên seed DB này vẫn có thể qua.

## 6 · Bonus

Tất cả trên **cùng 30 task dev đầu tiên** mỗi contract, k = 3, temperature 0.7, live, bằng `tools/bonus_eval.py`. Bảng đầy đủ ở `results/bonus/summary.md` (sinh bởi `tools/summarize.py`). Mỗi adapter chỉ khác adapter chính một thứ (α giữ 32 khi đổi r).

### 6a · Sweep rank × learning rate

| run | r | lr | trainable | loss cuối | tool pass^k | sql·few pass^k (base 0.10) |
|---|---|---|---|---|---|---|
| r4 | 4 | 2e-4 | 2,523,136 | 0.0055 | 1.00 | 0.30 |
| main | 16 | 2e-4 | 10,092,544 | 0.004 | 0.97 | 0.33 |
| r64 | 64 | 2e-4 | 40,370,176 | 0.0052 | 1.00 | 0.13 |
| lr5e-5 | 16 | 5e-5 | 10,092,544 | 0.0049 | 0.93 | 0.00 |
| lr5e-4 | 16 | 5e-4 | 10,092,544 | 0.0036 | 1.00 | 0.37 |

Trên tool-call, mọi cấu hình đều đạt 0.93–1.00, tức chênh nhau tối đa 2 task: task này đủ dễ để r = 4 (2.5M tham số) cũng đạt trần, nên rank không quan trọng ở đây. lr thấp (5e-5) là cấu hình duy nhất tụt (0.93) trong 1 epoch. Khác biệt rõ hơn ở SQL, contract không train: lr5e-5 làm SQL tụt xuống 0.00 (format chỉ 0.59, 37/90 lượt sai khối ```sql```), còn r64 chỉ còn 0.13. Loss cuối không xếp hạng giống pass^k: lr5e-5 có loss 0.0049, thấp hơn r64 và r4, nhưng tệ nhất trên cả hai contract.

### 6b · Attention-only ở số tham số tương đương
`--target q_proj,v_proj --r 72 --alpha 144`: 10,321,920 tham số so với 10,092,544 của all-linear r=16 (+2.3%, α/r = 2 ở cả hai).

| run | trainable | train phút | tool pass^k | tool pass^1 | sql·few pass^k |
|---|---|---|---|---|---|
| all-linear r=16 | 10,092,544 | 11.4 | 0.97 | 0.98 | 0.33 |
| q,v r=72 | 10,321,920 | 9.5 | 0.97 | 0.97 | 0.20 |

Trên tool-call hai cách bằng nhau (0.97), nên chúng tôi không tái hiện được kết luận của "LoRA Without Regret" (attention-only kém all-linear ở cùng số tham số, vì MLP chứa phần lớn khả năng học). Task đã ở trần nên phép đo này không đủ nhạy. Chênh lệch duy nhất là SQL (0.20 so với 0.33, 4 task), nằm trong vùng nhiễu.

### 6c · Train cả hai contract
`--contracts tool sql`: 1,407 rows (1,040 tool + 367 SQL), 14.7 phút.

| run | tool·zero pass^k | sql·zero pass^k | sql·few pass^k |
|---|---|---|---|
| base | 0.17 | 0.00 | 0.10 |
| adapter chỉ tool (main) | 0.97 | 0.00 | 0.33 |
| adapter tool + sql (both) | 0.97 | 1.00 | 0.80 |

Lúc này LogiX không còn contract nào chưa train, nên "regression" như §3 không còn đo được. Chúng tôi đo hai thứ thay thế. (1) **Interference:** thêm SQL vào train có làm tool-call kém đi so với adapter chỉ tool không? Không: cả hai đều đạt 0.97 trên cùng task. (2) **SQL so với base cùng prompt:** sql·zero tăng từ 0.00 lên 1.00. Thú vị là sql·few (0.80) thấp hơn sql·zero (1.00): adapter đã học format ở prompt zero, nên ví dụ few-shot giờ là thông tin thừa và có thể gây nhiễu. Muốn có regression đúng nghĩa thì cần một benchmark thứ ba nằm ngoài cả hai contract (`--regress <benchmark>`), và chúng tôi chưa làm.

### 6d · Export với `--no-template-kwargs`
Không chạy: hết thời gian trước deadline. Chúng tôi không có số cho mục này.
