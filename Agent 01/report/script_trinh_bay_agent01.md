# Kịch bản trình bày Agent 01

**Chủ đề:** AI Agents và Q-learning giải mê cung  
**Thời lượng gợi ý:** 8–10 phút  
**Người trình bày:** Dương Trọng Thắng – B23DCCN752

---

## 1. Mở đầu — khoảng 45 giây

**Lời trình bày:**

Em xin chào thầy và các bạn. Em là Dương Trọng Thắng, mã sinh viên B23DCCN752.

Trong phần Agent 01, em trình bày hai nội dung chính. Nội dung thứ nhất là tổng quan về AI Agent, bao gồm khái niệm, thành phần, quy trình hoạt động và các vấn đề cần kiểm soát. Nội dung thứ hai là một ví dụ thực hành về agent học tăng cường, sử dụng thuật toán Q-learning để tìm đường trong mê cung.

Mục tiêu của bài không chỉ là cho robot đi được từ điểm đầu đến điểm đích, mà còn làm rõ cách một agent quan sát trạng thái, lựa chọn hành động, nhận phản hồi từ môi trường và dần cải thiện chính sách của mình.

---

## 2. AI Agent là gì? — khoảng 1 phút

**Lời trình bày:**

AI Agent có thể hiểu là một hệ thống phần mềm nhận một mục tiêu, quan sát môi trường, lựa chọn hành động và tác động trở lại môi trường để tạo ra kết quả mong muốn.

Điểm khác biệt quan trọng giữa agent và một chương trình chỉ sinh câu trả lời là agent có khả năng thực hiện hành động. Tùy hệ thống, hành động đó có thể là gọi API, truy xuất dữ liệu, sử dụng công cụ, thay đổi trạng thái của hệ thống hoặc đưa ra quyết định trong một môi trường mô phỏng.

Mức tự chủ của agent không phải lúc nào cũng giống nhau. Có agent chỉ đề xuất bước tiếp theo và chờ người dùng xác nhận. Cũng có agent được phép tự thực hiện một chuỗi hành động trong phạm vi đã cấp quyền. Vì vậy, tự chủ cao không đồng nghĩa với việc không cần giám sát.

Ngoài ra, AI Agent không đồng nhất với mô hình ngôn ngữ lớn. LLM có thể đóng vai trò bộ xử lý trung tâm, nhưng một agent hoàn chỉnh còn cần mục tiêu, trạng thái, bộ nhớ, công cụ và cơ chế điều phối hành động. Trong bài thực hành này, agent Q-learning không sử dụng LLM.

---

## 3. Thành phần và chu trình hoạt động — khoảng 1 phút

**Chỉ dẫn:** Trỏ vào sơ đồ vòng tương tác giữa mục tiêu, agent và môi trường trong báo cáo.

**Lời trình bày:**

Một agent thường gồm bốn nhóm thành phần chính.

Thứ nhất là mục tiêu và các ràng buộc, dùng để xác định thế nào là hoàn thành nhiệm vụ và hành động nào được phép thực hiện.

Thứ hai là bộ xử lý trung tâm. Thành phần này có thể là mô hình học máy, LLM, thuật toán học tăng cường hoặc một tập luật.

Thứ ba là bộ nhớ, dùng để lưu trạng thái hiện tại, lịch sử tương tác hoặc kinh nghiệm từ các bước trước.

Cuối cùng là công cụ và môi trường, nơi agent thu thập thông tin và thực hiện hành động.

Chu trình hoạt động có thể tóm tắt như sau: agent tiếp nhận mục tiêu, quan sát trạng thái, lựa chọn hành động, nhận kết quả hoặc phần thưởng, sau đó cập nhật cách ra quyết định. Chu trình này tiếp tục cho đến khi đạt mục tiêu hoặc gặp điều kiện dừng.

---

## 4. Phân loại, ứng dụng và rủi ro — khoảng 1 phút

**Lời trình bày:**

Có thể phân loại agent theo nhiều cách. Theo cơ chế quyết định, ta có agent phản xạ theo luật, agent có mô hình môi trường, agent hướng mục tiêu, agent tối ưu độ hữu dụng và agent có khả năng học. Theo kiến trúc, có hệ một agent và hệ nhiều agent phối hợp hoặc cạnh tranh với nhau.

Agent có thể được ứng dụng trong chăm sóc khách hàng, tự động hóa quy trình, phân tích dữ liệu, hỗ trợ lập trình, vận hành hệ thống và điều khiển robot.

Tuy nhiên, khi agent được cấp thêm công cụ và quyền hành động thì phạm vi sai sót cũng tăng lên. Một số rủi ro chính là sử dụng sai quyền, hành động dựa trên dữ liệu không chính xác, khó truy vết quyết định và tối ưu sai mục tiêu. Vì vậy, hệ thống cần giới hạn quyền, ghi nhật ký, kiểm tra kết quả và yêu cầu con người phê duyệt đối với các thao tác quan trọng.

---

## 5. Bài toán Q-learning giải mê cung — khoảng 1 phút

**Chỉ dẫn:** Chuyển sang phần notebook và hình mê cung.

**Lời trình bày:**

Tiếp theo là phần thực hành Q-learning. Môi trường là một lưới kích thước 10 nhân 10. Giá trị 0 biểu diễn ô có thể đi qua, còn giá trị 1 là vật cản.

Robot bắt đầu tại tọa độ `(0, 0)` và mục tiêu là đi đến `(9, 9)`. Tại mỗi trạng thái, agent có bốn hành động: sang trái, sang phải, đi lên hoặc đi xuống.

Trạng thái của agent chính là vị trí hiện tại trong mê cung. Bảng Q lưu giá trị của từng hành động tại từng ô. Ban đầu toàn bộ bảng Q bằng 0, nghĩa là agent chưa biết hướng nào tốt hơn.

Hàm thưởng được thiết kế như sau: tới đích nhận `+50`, đụng vật cản nhận `-10`, còn mỗi bước đi hợp lệ chịu chi phí `-1`. Chi phí theo bước giúp agent ưu tiên đường đi ngắn thay vì di chuyển vòng quanh.

---

## 6. Cách Q-learning cập nhật kinh nghiệm — khoảng 1 phút 30 giây

**Lời trình bày:**

Agent được huấn luyện trong 5.000 episode. Mỗi episode bắt đầu lại từ ô xuất phát và kết thúc khi agent tới đích hoặc đụng vật cản.

Các tham số chính gồm tốc độ học alpha bằng `0,1`, hệ số chiết khấu gamma bằng `0,9` và epsilon ban đầu bằng `0,5`.

Alpha quy định mức độ agent tiếp nhận thông tin mới. Gamma thể hiện mức quan trọng của phần thưởng tương lai. Epsilon điều khiển sự cân bằng giữa khám phá và khai thác.

Khi chọn hành động theo epsilon-greedy, với xác suất epsilon, agent chọn ngẫu nhiên để khám phá. Trong trường hợp còn lại, agent chọn hành động có giá trị Q lớn nhất. Sau mỗi episode, epsilon được nhân với `0,995` và không giảm thấp hơn `0,01`. Nhờ vậy, giai đoạn đầu agent thử nhiều hướng khác nhau; về sau agent chủ yếu sử dụng kinh nghiệm đã học.

Sau mỗi bước, giá trị Q của cặp trạng thái–hành động được điều chỉnh dựa trên phần thưởng vừa nhận và giá trị tốt nhất có thể đạt được ở trạng thái tiếp theo. Qua nhiều lần lặp, các hành động dẫn đến đường đi hiệu quả sẽ có giá trị Q cao hơn.

---

## 7. Kết quả thực nghiệm — khoảng 1 phút 15 giây

**Chỉ dẫn:** Trỏ lần lượt vào hình đường đi và biểu đồ tổng phần thưởng.

**Lời trình bày:**

Sau huấn luyện, chương trình trích xuất đường đi bằng cách chọn hành động có giá trị Q tốt nhất tại mỗi trạng thái hợp lệ và chưa đi qua. Để tránh vòng lặp vô hạn, số bước trích xuất được giới hạn tối đa là 200.

Trong kết quả đã lưu, đường đi gồm 25 ô và robot đã tới được đích. Hình mê cung thể hiện rõ điểm xuất phát, điểm đích, vật cản và đường đi mà agent học được.

Biểu đồ phần thưởng cho thấy ở giai đoạn đầu, tổng thưởng thường thấp hoặc âm do agent còn khám phá và dễ đụng vật cản. Khi bảng Q được cập nhật, số episode có phần thưởng cao tăng lên. Đồ thị vẫn còn dao động vì epsilon không giảm về 0 hoàn toàn, nên agent vẫn tiếp tục thử một số hành động ngẫu nhiên.

Kết quả 25 ô có thể thay đổi giữa các lần chạy vì quá trình chọn hành động có yếu tố ngẫu nhiên. Điều cần quan sát là agent học được một chính sách có khả năng dẫn từ điểm đầu đến đúng điểm đích.

---

## 8. Nhận xét và kết luận — khoảng 1 phút

**Lời trình bày:**

Qua bài thực hành, có thể thấy Q-learning không cần biết trước mô hình chuyển trạng thái của mê cung. Agent học trực tiếp từ việc thử hành động và nhận phần thưởng.

Chất lượng chính sách phụ thuộc đáng kể vào cách thiết kế phần thưởng và lựa chọn tham số. Nếu phạt bước đi quá nhỏ, agent có thể không ưu tiên đường ngắn. Nếu epsilon giảm quá nhanh, agent có thể dừng khám phá trước khi tìm được hướng tốt. Ngược lại, nếu tiếp tục khám phá quá nhiều thì kết quả sẽ dao động và thời gian hội tụ kéo dài.

Từ ví dụ này, chu trình của một AI Agent được thể hiện khá rõ: có mục tiêu, quan sát trạng thái, thực hiện hành động, nhận phản hồi và cập nhật cách ra quyết định. Đây cũng là nền tảng để phát triển các agent phức tạp hơn trong môi trường có nhiều trạng thái, nhiều hành động hoặc có nhiều agent cùng tương tác.

Phần trình bày Agent 01 của em xin kết thúc tại đây. Em cảm ơn thầy và các bạn đã lắng nghe.

---

## 9. Câu hỏi dự kiến

### Câu 1: Tại sao mỗi bước hợp lệ lại bị trừ 1 điểm?

Chi phí `-1` tạo động lực để agent tìm đường ngắn hơn. Nếu mọi bước đều có thưởng bằng 0, các đường đi dài và ngắn có thể không được phân biệt rõ, miễn là cuối cùng đều tới đích.

### Câu 2: Vì sao không đặt epsilon bằng 0 ngay từ đầu?

Khi bảng Q ban đầu toàn bằng 0, agent chưa có kinh nghiệm để biết hành động tốt. Nếu không khám phá, agent dễ phụ thuộc vào lựa chọn ban đầu và có thể không tìm thấy đường đi phù hợp.

### Câu 3: Q-learning khác tìm đường bằng BFS hoặc A* như thế nào?

BFS và A* sử dụng cấu trúc môi trường đã biết để tìm đường trực tiếp. Q-learning học chính sách thông qua tương tác và phần thưởng, nên phù hợp hơn khi quy luật môi trường hoặc kết quả hành động chưa biết đầy đủ. Với mê cung cố định, BFS hoặc A* thường nhanh và bảo đảm hơn; mục đích dùng Q-learning ở đây là minh họa cơ chế học tăng cường.

### Câu 4: Kết quả có luôn là 25 ô không?

Không nhất thiết. Quá trình huấn luyện có yếu tố ngẫu nhiên và notebook chưa cố định seed, nên bảng Q và đường được trích xuất có thể khác giữa các lần chạy. Kết quả đang báo cáo là 25 ô và đã tới đích.

### Câu 5: Hạn chế của thử nghiệm này là gì?

Mê cung nhỏ và cố định, không có vật cản thay đổi, chưa so sánh nhiều seed và chưa đánh giá độ dài đường đi so với nghiệm tối ưu xác định bằng thuật toán tìm kiếm. Đây là mô hình minh họa cơ chế Q-learning, chưa phải hệ điều hướng thực tế.

