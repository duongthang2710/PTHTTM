# Kịch bản trình bày Agent 02

**Chủ đề:** So sánh agent Q-learning và agent dựa trên luật trong bài toán cạnh tranh giảm giá  
**Thời lượng gợi ý:** 12–15 phút  
**Người trình bày:** Dương Trọng Thắng – B23DCCN752

---

## 1. Mở đầu — khoảng 45 giây

**Lời trình bày:**

Em xin chào thầy và các bạn. Trong Agent 02, em nghiên cứu một hệ nhiều agent gồm hai người bán cùng kinh doanh một sản phẩm trên sàn thương mại điện tử.

Mỗi người bán phải chọn một trong hai hành động: giữ nguyên giá hoặc giảm giá. Bài toán đặt ra là giảm giá có thể tăng khả năng bán được hàng, nhưng đồng thời làm giảm lợi nhuận trên mỗi sản phẩm. Vì vậy, agent cần cân bằng giữa sản lượng bán và biên lợi nhuận.

Em so sánh hai cách ra quyết định: agent học tăng cường sử dụng Q-learning dạng bảng và agent dựa trên luật if–else được thiết kế sẵn.

---

## 2. Mục tiêu và thiết kế tổng thể — khoảng 1 phút

**Lời trình bày:**

Bài làm có bốn mục tiêu chính.

Thứ nhất, mô hình hóa đầy đủ các thành phần gồm agent, môi trường, trạng thái, hành động, phần thưởng và chính sách.

Thứ hai, cài đặt riêng môi trường, agent Q-learning và agent luật bằng Python, đồng thời tách giai đoạn huấn luyện khỏi giai đoạn đánh giá.

Thứ ba, thực hiện năm nhóm thí nghiệm từ A đến E: baseline, theo dõi quá trình học, thay đổi tốc độ học, thay đổi mức khám phá và đánh giá trên nhiều seed.

Cuối cùng, bài làm mở rộng sang trường hợp hai agent cùng học, thay đổi điều kiện thị trường và thử nghiệm một agent dựa trên mô hình.

Điểm quan trọng trong cách đánh giá là bảng Q được đóng băng, epsilon được đặt bằng 0 và sử dụng seed đánh giá riêng. Nhờ vậy, kết quả đánh giá phản ánh chính sách đã học thay vì tiếp tục bị thay đổi trong lúc đo.

---

## 3. Môi trường mô phỏng — khoảng 1 phút 30 giây

**Chỉ dẫn:** Trỏ vào sơ đồ vòng tương tác của hai agent.

**Lời trình bày:**

Trạng thái cục bộ của mỗi agent gồm hai thành phần: mức nhu cầu thị trường hiện tại và hành động của đối thủ ở bước trước.

Nhu cầu có hai mức: thấp hoặc cao. Hành động cũng có hai lựa chọn: `0` là không giảm giá và `1` là giảm giá. Vì vậy mỗi agent có 4 trạng thái và 2 hành động.

Hai agent ra quyết định đồng thời, nên không agent nào biết hành động hiện tại của đối thủ khi chọn hành động của mình.

Xác suất khách mua hàng bắt đầu từ `0,30`, tăng thêm `0,25` khi nhu cầu cao, tăng `0,15` nếu chính agent giảm giá và giảm `0,10` nếu đối thủ giảm giá. Khi nhu cầu thấp có 10 khách tiềm năng; khi nhu cầu cao có 20 khách.

Giá gốc của sản phẩm là 10, giá vốn là 5 và mức giảm giá tham chiếu là 20 phần trăm. Như vậy, lợi nhuận mỗi sản phẩm là 5 nếu không giảm giá và chỉ còn 3 nếu giảm giá.

Mỗi episode có 20 bước. Sau mỗi bước, nhu cầu mới được sinh ngẫu nhiên và hành động vừa thực hiện trở thành thông tin về hành động trước ở bước tiếp theo.

---

## 4. Hai agent được so sánh — khoảng 1 phút 15 giây

**Lời trình bày:**

Agent thứ nhất dùng Q-learning dạng bảng. Bảng Q có kích thước `4 × 2`, tương ứng 4 trạng thái và 2 hành động. Tham số baseline gồm alpha bằng `0,10`, gamma bằng `0,90`; epsilon bắt đầu từ `0,20`, giảm theo hệ số `0,995` và có giá trị tối thiểu `0,02`.

Agent thứ hai sử dụng luật cố định. Khi nhu cầu thấp, agent không giảm giá. Khi nhu cầu cao, agent chỉ giảm giá nếu đối thủ đã giảm giá ở bước trước. Agent luật không cập nhật hành vi dựa trên phần thưởng.

Phân tích lợi nhuận kỳ vọng cho thấy khi đối thủ là agent luật, phương án tối ưu của agent RL là luôn giữ nguyên giá. Chính sách này có lợi nhuận kỳ vọng bằng 35 mỗi bước. Agent luật trong tình huống tham chiếu cũng thực tế luôn giữ nguyên giá. Vì vậy, trong môi trường này, RL tốt nhất chỉ có thể hòa với agent luật chứ không thể vượt trội về kỳ vọng.

Đây là một điểm rất quan trọng để diễn giải kết quả: nếu hai agent cho kết quả gần nhau thì chưa thể kết luận RL học kém; có thể agent luật đã trùng với chính sách tối ưu.

---

## 5. Quy trình thí nghiệm — khoảng 1 phút

**Lời trình bày:**

Ở cấu hình baseline, agent RL được huấn luyện trong 5.000 episode trước một đối thủ luật cố định. Sau đó, chính sách được đánh giá trong 500 episode, tương đương 10.000 bước.

Để so sánh công bằng, agent RL và agent luật được đặt lần lượt vào cùng một vị trí, gặp cùng loại đối thủ và sử dụng cùng chuỗi ngẫu nhiên trong đánh giá.

Bên cạnh baseline, em chạy các giá trị alpha là `0,01`, `0,10` và `0,50`; thử năm cấu hình epsilon; sau đó lặp lại trên 10 seed độc lập gồm 11, 22, 33 đến 110.

Các chỉ số chính gồm thưởng trung bình mỗi bước, tỷ lệ giảm giá, số lần chính sách tham lam thay đổi, số seed đạt chính sách tối ưu và độ lệch chuẩn giữa các lần chạy.

---

## 6. Kết quả baseline — khoảng 1 phút

**Chỉ dẫn:** Trỏ vào bảng kết quả baseline và bảng Q.

**Lời trình bày:**

Trong baseline với seed 42, agent RL học được chính sách không giảm giá ở cả bốn trạng thái. Trong 10.000 bước đánh giá, RL đạt trung bình `34,5565` lợi nhuận mỗi bước. Agent luật ở ghế đối thủ đạt `34,6720`.

Chênh lệch nhỏ giữa hai ghế chỉ xuất phát từ doanh số ngẫu nhiên. Giá trị kỳ vọng chính xác của cả hai chính sách đều là 35.

Bảng Q cũng cho thấy ở cả bốn trạng thái, giá trị của hành động không giảm giá đều lớn hơn hành động giảm giá. Điều này phù hợp với phân tích lý thuyết trước khi chạy mô phỏng.

Kết quả baseline cho thấy agent RL có thể học lại chính sách tối ưu vốn đã được mã hóa trực tiếp trong agent luật.

---

## 7. Ảnh hưởng của tốc độ học và khám phá — khoảng 2 phút

**Chỉ dẫn:** Trỏ vào các biểu đồ và bảng của thí nghiệm C, D.

**Lời trình bày:**

Với tốc độ học alpha bằng `0,01`, agent cập nhật chậm và chính sách tương đối ổn định. Kết quả đánh giá đạt khoảng `34,55 ± 1,33`, với 9 trên 10 seed đạt tối ưu. Tuy nhiên, agent cần nhiều dữ liệu hơn để sửa các lựa chọn ban đầu.

Với alpha bằng `0,10`, kết quả tốt nhất trong ba cấu hình là `34,72 ± 0,75`, cũng có 9 trên 10 seed đạt tối ưu. Đây là cấu hình cân bằng tốt hơn giữa tốc độ học và độ ổn định.

Khi alpha tăng lên `0,50`, mỗi quan sát mới ảnh hưởng quá mạnh đến bảng Q. Chính sách thay đổi trung bình hơn 827 lần trong nửa sau huấn luyện, kết quả giảm còn `32,91 ± 2,46` và chỉ 5 trên 10 seed đạt tối ưu.

Đối với epsilon, nếu đặt bằng 0 ngay từ đầu, agent không khám phá và chỉ có 3 trên 10 seed đạt tối ưu. Ngược lại, epsilon cố định quá cao làm agent tiếp tục giảm giá ngẫu nhiên quá nhiều, nên lợi nhuận cũng giảm.

Lịch epsilon từ `0,20` giảm xuống `0,02` cho kết quả tốt nhất trong các cấu hình đã thử. Điều này cho thấy agent cần khám phá đủ ở giai đoạn đầu, sau đó chuyển dần sang khai thác chính sách tốt.

---

## 8. So sánh công bằng trên nhiều seed — khoảng 1 phút 30 giây

**Chỉ dẫn:** Trỏ vào bảng kết quả 10 seed và khoảng tin cậy.

**Lời trình bày:**

Khi đánh giá trên 10 seed, RL baseline đạt trung bình `34,724 ± 0,747`, còn agent luật đạt `34,985 ± 0,178`.

Ở 9 trên 10 seed, hai agent tạo ra hành vi thực tế giống nhau và cho kết quả bằng nhau trên cùng chuỗi nhu cầu. Riêng seed 33, RL học sai ở trạng thái nhu cầu thấp và chọn giảm giá, khiến lợi nhuận giảm còn `32,641`, thấp hơn agent luật khoảng `2,617` mỗi bước.

Hiệu trung bình theo cặp giữa RL và agent luật là `-0,262`. Khoảng tin cậy 95 phần trăm là từ `-0,854` đến `0,330`, có chứa 0. Vì vậy, trong mô hình tham chiếu này, chưa có bằng chứng thống kê cho thấy một bên tốt hơn bên còn lại.

Kết quả cũng cho thấy không nên đánh giá thuật toán học tăng cường bằng một seed duy nhất. Nếu chỉ quan sát seed 33, ta có thể kết luận RL kém rõ rệt; nhưng nếu chọn một trong chín seed còn lại thì hai phương pháp lại hòa nhau.

---

## 9. Khi hai agent cùng học — khoảng 1 phút

**Lời trình bày:**

Khi đối thủ cố định, agent RL đang học trong một môi trường tương đối ổn định. Nhưng khi cả hai agent đều học, chính sách của mỗi bên liên tục thay đổi, khiến môi trường nhìn từ phía agent còn lại trở thành không dừng.

Trong thí nghiệm hai agent Q-learning cùng học, lợi nhuận đánh giá trung bình giảm từ `34,724` xuống `33,266`, độ lệch chuẩn tăng từ `0,747` lên `2,469`, và 5 trên 10 seed kết thúc ở cặp chính sách kém.

Ở một số seed, hai agent cùng giảm giá ở nhiều trạng thái, tạo ra một dạng chiến tranh giá nhỏ: xác suất bán có thể tăng nhưng biên lợi nhuận của cả hai giảm.

Kết quả này minh họa khó khăn đặc trưng của học tăng cường đa agent: dữ liệu mà một agent quan sát phụ thuộc vào một đối thủ cũng đang thay đổi cách hành động.

---

## 10. Thay đổi môi trường và agent cải tiến — khoảng 1 phút

**Lời trình bày:**

Agent luật hoạt động tốt trong cấu hình tham chiếu vì luật của nó tình cờ trùng với chính sách tối ưu. Tuy nhiên, khi mức giảm giá chỉ còn 5 phần trăm, chi phí giảm giá thấp hơn và chính sách cố định không còn phù hợp.

Trong trường hợp này, agent RL đạt trung bình `36,72`, cao hơn mức khoảng `34,99` của agent luật. Điều này thể hiện ưu điểm của agent học: có khả năng thích nghi khi quan hệ giữa hành động và phần thưởng thay đổi.

Bài làm cũng thử một agent dựa trên mô hình. Thay vì chỉ cập nhật Q từ từng mẫu riêng lẻ, agent ước lượng lợi nhuận và chuyển trạng thái bằng trung bình mẫu rồi lập kế hoạch trên mô hình đã học. Phương pháp này tiến gần nghiệm tối ưu ổn định hơn trong các kịch bản thử nghiệm, vì ảnh hưởng của nhiễu giảm dần khi có thêm dữ liệu.

---

## 11. Hạn chế và kết luận — khoảng 1 phút

**Lời trình bày:**

Mô phỏng hiện tại vẫn có một số hạn chế. Trạng thái chưa chứa hành động trước của chính agent nên chưa hoàn toàn thỏa tính Markov. Nhu cầu chỉ có hai mức và được sinh độc lập. Mô hình chưa xét tồn kho, khách hàng trung thành, chi phí thay đổi giá hoặc nhiều mức giảm giá khác nhau. Các hệ số chuyển đổi cũng mang tính minh họa, chưa được ước lượng từ dữ liệu thị trường thật.

Từ kết quả, em rút ra ba kết luận chính.

Thứ nhất, một agent dựa trên luật có thể rất hiệu quả khi luật phù hợp với môi trường, đồng thời ổn định và dễ giải thích.

Thứ hai, Q-learning linh hoạt hơn nhưng nhạy với alpha, epsilon, seed và cách biểu diễn trạng thái. Vì vậy cần đánh giá trên nhiều lần chạy và tách biệt rõ huấn luyện với đánh giá.

Thứ ba, ưu điểm thích nghi của RL thể hiện rõ hơn khi môi trường thay đổi. Tuy nhiên, trong hệ nhiều agent cùng học, tính không dừng làm quá trình học khó ổn định hơn đáng kể.

Phần trình bày Agent 02 của em xin kết thúc tại đây. Em cảm ơn thầy và các bạn đã lắng nghe.

---

## 12. Câu hỏi dự kiến

### Câu 1: Tại sao agent RL không vượt được agent luật trong baseline?

Vì trong cấu hình giảm giá 20 phần trăm, chính sách tối ưu khi gặp agent luật là luôn không giảm giá. Agent luật cũng thực tế thực hiện đúng chính sách này. Do đó, RL tốt nhất chỉ có thể học lại cùng hành vi và đạt kết quả ngang bằng về kỳ vọng.

### Câu 2: Vì sao phải tách huấn luyện và đánh giá?

Trong huấn luyện, agent còn khám phá và bảng Q tiếp tục thay đổi. Khi đánh giá, bảng Q được đóng băng và epsilon bằng 0 để đo đúng chất lượng chính sách tham lam đã học. Nếu trộn hai giai đoạn, kết quả sẽ bị ảnh hưởng bởi các hành động khám phá ngẫu nhiên.

### Câu 3: Vì sao cần dùng nhiều seed?

Kết quả chịu cả nhiễu doanh số lẫn ngẫu nhiên trong quá trình khám phá. Báo cáo cho thấy 9 seed RL hòa agent luật, nhưng seed 33 lại thua khoảng 2,62 mỗi bước. Một seed duy nhất có thể dẫn đến kết luận sai lệch về chất lượng thuật toán.

### Câu 4: Alpha lớn có phải lúc nào cũng học nhanh hơn không?

Alpha lớn giúp giá trị Q phản ứng nhanh với mẫu mới, nhưng trong môi trường có phần thưởng nhiễu, nó cũng làm ước lượng dao động mạnh. Ở đây alpha bằng 0,50 tạo nhiều lần đổi chính sách và kết quả kém hơn alpha bằng 0,10.

### Câu 5: Tại sao giảm giá 5 phần trăm lại làm RL tốt hơn agent luật?

Khi mức giảm chỉ còn 5 phần trăm, biên lợi nhuận bị mất ít hơn trong khi xác suất bán vẫn tăng. Quan hệ lợi ích–chi phí của hành động đã thay đổi, nhưng luật cố định không tự điều chỉnh. RL học từ phần thưởng nên có thể tìm ra chính sách phù hợp hơn.

### Câu 6: Vì sao hai agent cùng học lại khó hơn?

Vì chính sách của đối thủ thay đổi trong lúc agent đang học. Từ góc nhìn của mỗi agent, cùng một hành động có thể cho kết quả khác nhau ở những thời điểm khác nhau. Điều này phá vỡ giả định môi trường dừng của Q-learning đơn agent và làm chính sách dễ dao động.

### Câu 7: Có thể cải tiến mô hình như thế nào?

Có thể bổ sung hành động trước của chính agent vào trạng thái, dùng tốc độ học giảm dần, mở rộng nhiều mức giảm giá, đưa tồn kho và khách hàng trung thành vào môi trường, huấn luyện luân phiên hai agent hoặc sử dụng thuật toán dành riêng cho multi-agent reinforcement learning.

