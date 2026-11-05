"""Build complete notebooks plus DOCX/PDF report from local Demo1 artifacts only."""
from pathlib import Path
import json, sys, textwrap
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm, Inches, Pt, RGBColor

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
DIAG = ROOT / "Diagnosis"
HOUSE = ROOT / "House_Price_Prediction"
OUT_DOCX = DOCS / "A01_XX_hoten.000.docx"
OUT_PDF = DOCS / "A01_XX_hoten.000.pdf"


def md(text): return {"cell_type":"markdown","metadata":{},"source":[x+"\n" for x in text.strip().splitlines()]}
def code(text): return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":[x+"\n" for x in text.strip().splitlines()]}
def notebook(cells):
    return {"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
        "language_info":{"name":"python","version":"3.13"}},"nbformat":4,"nbformat_minor":5}


def build_notebooks():
    diag_cells = [
        md("# Hệ hỗ trợ chẩn đoán nguy cơ tiểu đường\n**Assignment 01 – Structured Data → Feature Vector → Traditional ML → Application**"),
        md("## 1. System and Problem Definition\nHệ nhận 8 phép đo của một bệnh nhân, biểu diễn thành vector số $x\\in R^8$, tiền xử lý, học từ dữ liệu có nhãn và dự đoán $y\\in\\{0,1\\}$. Bài toán chính thức: *Với vector đặc trưng của một bệnh nhân chưa từng thấy, dự đoán lớp không mắc/có nguy cơ tiểu đường.*"),
        md("## 2. Intelligent System Diagram\n`Bệnh nhân → 8 chỉ số → vector đặc trưng → impute/scale → mô hình → xác suất/lớp → hỗ trợ sàng lọc`"),
        md("## 3–7. Dataset, Representation, Feature Analysis, EDA\nMỗi dòng là một bệnh nhân; 768 quan sát, 8 đặc trưng số và nhãn Outcome. Các đặc trưng: Pregnancies, Glucose, BloodPressure, SkinThickness, Insulin, BMI, DiabetesPedigreeFunction, Age. File sử dụng: `diabetes.csv`. Ba biểu đồ phân phối được tạo trong `charts/`."),
        code("from pathlib import Path\nimport pandas as pd\nROOT=Path.cwd()\nif ROOT.name!='Diagnosis': ROOT=ROOT/'Diagnosis'\ndf=pd.read_csv(ROOT/'diabetes.csv')\ndisplay(df.head(), df.describe(), df['Outcome'].value_counts())"),
        md("## 8–18. Train/Test Split, Baseline, 5 Models, Evaluation and 3 Experiments\nTách 80/20 có stratify và random_state=42. Baseline luôn đoán lớp phổ biến. Năm mô hình: Logistic Regression, KNN, SVM, Decision Tree, Random Forest. Năm độ đo: Accuracy, Precision, Recall, F1, ROC-AUC; ma trận nhầm lẫn được báo cáo thêm. Thí nghiệm 1 so sánh mô hình; thí nghiệm 2 thay max_depth; thí nghiệm 3 thay scaling/tập đặc trưng."),
        code("import sys\nsys.path.insert(0,str(ROOT))\nfrom train_model import main\nmain()"),
        code("display(pd.read_csv(ROOT/'model_results.csv'))\ndisplay(pd.read_csv(ROOT/'hyperparameter_experiment.csv'))\ndisplay(pd.read_csv(ROOT/'representation_experiment.csv'))"),
        md("## 19–20. Application and System Demonstration\nỨng dụng web: `python web_app.py` (cổng 8001). Mobile: `flet run mobile_app.py`. Ba ca demo nên gồm nguy cơ thấp, ranh giới và cao; quan sát xác suất thay đổi theo đầu vào."),
        code("import joblib\nb=joblib.load(ROOT/'best_model.pkl')\ncases=df.iloc[[1,5,0]][b['features']]\np=b['model'].predict(cases); prob=b['model'].predict_proba(cases)[:,1]\ndisplay(cases.assign(Prediction=p, Probability=prob))"),
        md("## 21–22. Reflection and Conclusion\nTrí tuệ nằm ở khả năng học quan hệ thống kê và khái quát sang ca mới; mô hình không phải toàn bộ hệ thống. Vector giữ các phép đo có cấu trúc nhưng bỏ qua bệnh sử, thuốc, diễn tiến thời gian, hình ảnh và bối cảnh xã hội. Có thể mở rộng bằng chuỗi hồ sơ, ảnh y khoa, graph quan hệ bệnh–triệu chứng hoặc embedding. Random Forest được chọn theo F1 và ROC-AUC, nhưng không thay thế bác sĩ."),
    ]
    house_cells = [
        md("# Hệ dự đoán giá nhà Việt Nam\n**Assignment 01 – Structured Data → Feature Vector → Traditional ML → Application**"),
        md("## 1. System and Problem Definition\nHệ nhận thông tin căn nhà, chuyển thành vector số + one-hot và dự đoán giá tỷ VNĐ. Bài toán chính thức: *Với đặc trưng một căn nhà chưa từng thấy, dự đoán giá bán liên tục $\\hat y\\in R$.*"),
        md("## 2. Intelligent System Diagram\n`Người dùng → thông tin nhà → impute + scale + one-hot → mô hình hồi quy → giá ước tính → tham khảo quyết định`"),
        md("## 3–7. Dataset, Representation, Feature Analysis, EDA\nFile `vietnam_housing_dataset.csv` có 30.229 dòng. Dùng 6 đặc trưng số và 4 đặc trưng phân loại; Address được loại để tránh cardinality cao/rò rỉ vị trí dạng chuỗi. Xử lý thiếu bằng median/mode, one-hot category, chuẩn hóa số; lọc 5–95 percentile của Price và Area. Ba biểu đồ phân phối được lưu trong `charts/`."),
        code("from pathlib import Path\nimport pandas as pd\nROOT=Path.cwd()\nif ROOT.name!='House_Price_Prediction': ROOT=ROOT/'House_Price_Prediction'\ndf=pd.read_csv(ROOT/'vietnam_housing_dataset.csv')\ndisplay(df.head(), df.describe(include='all').T, df.isna().sum())"),
        md("## 8–18. Train/Test Split, Baseline, 5 Models, Evaluation and 3 Experiments\nTách 80/20, random_state=42. Baseline dự đoán median. Năm mô hình: Linear, Ridge, Decision Tree, Random Forest, Gradient Boosting. Năm độ đo: MAE, MSE, RMSE, R², MAPE. Thí nghiệm 1 so sánh mô hình; thí nghiệm 2 thay max_depth; thí nghiệm 3 thay tập biểu diễn."),
        code("import sys\nsys.path.insert(0,str(ROOT))\nfrom train_model import main\nmain()"),
        code("display(pd.read_csv(ROOT/'model_results.csv'))\ndisplay(pd.read_csv(ROOT/'hyperparameter_experiment.csv'))\ndisplay(pd.read_csv(ROOT/'representation_experiment.csv'))"),
        md("## 19–20. Application and System Demonstration\nỨng dụng web: `python web_app.py` (cổng 8002). Mobile: `flet run mobile_app.py`. Demo ít nhất ba căn nhà nhỏ, trung bình và lớn."),
        code("import joblib\nb=joblib.load(ROOT/'best_model.pkl')\nsamples=pd.DataFrame([{'Area':40,'Frontage':4,'Access Road':3,'Floors':2,'Bedrooms':2,'Bathrooms':1,'House direction':None,'Balcony direction':None,'Legal status':'Have certificate','Furniture state':'Basic'},{'Area':70,'Frontage':5,'Access Road':5,'Floors':3,'Bedrooms':3,'Bathrooms':2,'House direction':None,'Balcony direction':None,'Legal status':'Have certificate','Furniture state':'Full'},{'Area':120,'Frontage':7,'Access Road':10,'Floors':4,'Bedrooms':5,'Bathrooms':4,'House direction':None,'Balcony direction':None,'Legal status':'Have certificate','Furniture state':'Full'}])[b['features']]\nsamples.assign(Predicted_Billion_VND=b['model'].predict(samples))"),
        md("## 21–22. Reflection and Conclusion\nBiểu diễn giữ diện tích, hình học, phòng, pháp lý và nội thất nhưng mất tọa độ chính xác, thời điểm, chất lượng xây dựng, tiện ích và biến động thị trường. Vì vậy R² còn khiêm tốn. Có thể cải thiện bằng geocoding, chuỗi thời gian, ảnh hoặc graph khu vực. Random Forest được chọn theo R² cao và RMSE thấp nhất; kết quả chỉ mang tính tham khảo."),
    ]
    (DIAG / "Diagnosis_System_Complete.ipynb").write_text(json.dumps(notebook(diag_cells), ensure_ascii=False, indent=1), encoding="utf-8")
    (HOUSE / "House_Price_Prediction_Complete.ipynb").write_text(json.dumps(notebook(house_cells), ensure_ascii=False, indent=1), encoding="utf-8")


def style_doc(doc):
    sec=doc.sections[0]; sec.top_margin=Cm(2); sec.bottom_margin=Cm(2); sec.left_margin=Cm(2.5); sec.right_margin=Cm(2)
    normal=doc.styles['Normal']; normal.font.name='Times New Roman'; normal.font.size=Pt(12)
    normal.paragraph_format.space_after=Pt(6); normal.paragraph_format.line_spacing=1.25
    for name,size,color in [('Title',24,'17365D'),('Heading 1',16,'17365D'),('Heading 2',14,'2F5597'),('Heading 3',12,'4472C4')]:
        s=doc.styles[name]; s.font.name='Times New Roman'; s.font.size=Pt(size); s.font.color.rgb=RGBColor.from_string(color)


def add_heading(doc, text, level=1): doc.add_heading(text, level=level)
def add_p(doc, text, bold_prefix=None):
    p=doc.add_paragraph();
    if bold_prefix and text.startswith(bold_prefix): p.add_run(bold_prefix).bold=True; p.add_run(text[len(bold_prefix):])
    else: p.add_run(text)
    return p
def add_table(doc, df, digits=4):
    df=df.copy(); table=doc.add_table(rows=1, cols=len(df.columns)); table.alignment=WD_TABLE_ALIGNMENT.CENTER; table.style='Table Grid'
    for i,c in enumerate(df.columns): table.rows[0].cells[i].text=str(c)
    for _,row in df.iterrows():
        cells=table.add_row().cells
        for i,v in enumerate(row): cells[i].text=f"{v:.{digits}f}" if isinstance(v,(float,)) else str(v)
    for row in table.rows:
        for cell in row.cells: cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return table
def add_image(doc, path, caption):
    doc.add_picture(str(path), width=Inches(5.9)); p=doc.paragraphs[-1]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    c=doc.add_paragraph(caption); c.alignment=WD_ALIGN_PARAGRAPH.CENTER; c.runs[0].italic=True


def predict_demos():
    db=joblib.load(DIAG/'best_model.pkl'); d=pd.read_csv(DIAG/'diabetes.csv').iloc[[1,5,0]][db['features']]
    dp=db['model'].predict(d); dq=db['model'].predict_proba(d)[:,1]
    dt=d[['Glucose','BMI','Age']].copy(); dt.insert(0,'Ca',['Thấp','Trung gian','Cao']); dt['Dự đoán']=dp; dt['Xác suất']=dq
    hb=joblib.load(HOUSE/'best_model.pkl'); hs=pd.DataFrame([
        {'Area':40,'Frontage':4,'Access Road':3,'Floors':2,'Bedrooms':2,'Bathrooms':1,'House direction':None,'Balcony direction':None,'Legal status':'Have certificate','Furniture state':'Basic'},
        {'Area':70,'Frontage':5,'Access Road':5,'Floors':3,'Bedrooms':3,'Bathrooms':2,'House direction':None,'Balcony direction':None,'Legal status':'Have certificate','Furniture state':'Full'},
        {'Area':120,'Frontage':7,'Access Road':10,'Floors':4,'Bedrooms':5,'Bathrooms':4,'House direction':None,'Balcony direction':None,'Legal status':'Have certificate','Furniture state':'Full'}])[hb['features']]
    ht=hs[['Area','Floors','Bedrooms','Bathrooms']].copy(); ht.insert(0,'Ca',['Nhà nhỏ','Nhà vừa','Nhà lớn']); ht['Giá dự đoán (tỷ)']=hb['model'].predict(hs)
    return dt,ht


def build_docx():
    dr=pd.read_csv(DIAG/'model_results.csv'); dh=pd.read_csv(DIAG/'hyperparameter_experiment.csv'); dx=pd.read_csv(DIAG/'representation_experiment.csv')
    hr=pd.read_csv(HOUSE/'model_results.csv'); hh=pd.read_csv(HOUSE/'hyperparameter_experiment.csv'); hx=pd.read_csv(HOUSE/'representation_experiment.csv')
    ds=json.loads((DIAG/'training_summary.json').read_text(encoding='utf-8')); hs=json.loads((HOUSE/'training_summary.json').read_text(encoding='utf-8'))
    demo_d,demo_h=predict_demos(); doc=Document(); style_doc(doc)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run('HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG'); r.bold=True; r.font.size=Pt(14)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run('BÁO CÁO ASSIGNMENT 01'); r.bold=True; r.font.size=Pt(24); r.font.color.rgb=RGBColor(23,54,93)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run('XÂY DỰNG HAI HỆ THỐNG HỌC MÁY TRÊN WEB VÀ MOBILE').bold=True
    for t in ['Họ và tên: ........................................................','Lớp: ........................','Mã sinh viên: ........................','Giảng viên: PGS.TS. Đinh Quế Trần']:
        p=doc.add_paragraph(t); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()
    add_heading(doc,'TÓM TẮT',1)
    add_p(doc,'Báo cáo xây dựng hai hệ thống thông minh sử dụng dữ liệu có cấu trúc: (1) hỗ trợ chẩn đoán nguy cơ tiểu đường, và (2) dự đoán giá nhà Việt Nam. Mỗi hệ thống được biểu diễn bằng vector đặc trưng, có baseline, năm mô hình học máy truyền thống, năm độ đo, ba thí nghiệm có kiểm soát, lựa chọn mô hình cuối và triển khai ứng dụng web lẫn mobile. Toàn bộ kết quả được tái lập với train/test 80/20 và random_state=42.')
    add_heading(doc,'1. CƠ SỞ LÝ THUYẾT VÀ LIÊN HỆ SLIDE 01',1)
    add_p(doc,'Một hệ thống thông minh nhỏ không chỉ là mô hình đã huấn luyện. Chuỗi đầy đủ là: Môi trường/Người dùng → Dữ liệu vào → Biểu diễn nội bộ → Tiền xử lý → Học/mô hình → Dự đoán → Đầu ra hỗ trợ quyết định. Bài làm thuộc giai đoạn Statistical ML trong lịch sử AI: con người thiết kế đặc trưng, thuật toán học quan hệ dự đoán từ ví dụ.')
    add_p(doc,'Với dữ liệu có giám sát D={(xᵢ,yᵢ)} từ i=1..N, mỗi quan sát được biểu diễn bởi vector xᵢ∈Rᵈ (sau mã hóa). Mô hình học hàm ŷ=fθ(x). Huấn luyện tối thiểu hóa sai số trên tập train; tập test độc lập 20% ước lượng khả năng khái quát. Không dùng test để huấn luyện nhằm tránh đánh giá lạc quan và rò rỉ dữ liệu.')
    add_p(doc,'Baseline là mốc đơn giản để trả lời liệu mô hình có học được điều hữu ích hơn chiến lược ngây thơ hay không. Phân loại dùng lớp phổ biến nhất; hồi quy dùng trung vị giá. Một mô hình chỉ được chọn khi cải thiện baseline và phù hợp độ đo của bài toán.')
    add_heading(doc,'2. KIẾN TRÚC HỆ THỐNG',1)
    add_p(doc,'Hệ chẩn đoán: Bệnh nhân → 8 chỉ số → vector số → impute/scale → bộ phân loại → xác suất và lớp → cảnh báo hỗ trợ sàng lọc.')
    add_p(doc,'Hệ giá nhà: Thông tin căn nhà → 6 số + 4 danh mục → median/mode + standardization + one-hot → bộ hồi quy → giá tỷ VNĐ → tham khảo quyết định.')
    add_p(doc,'Web dùng FastAPI với giao diện responsive; mobile dùng Flet. Cả hai tải đúng pipeline đã lưu, do đó biểu diễn và tiền xử lý khi suy luận giống huấn luyện.')
    add_heading(doc,'3. HỆ 1 – HỖ TRỢ CHẨN ĐOÁN TIỂU ĐƯỜNG',1)
    add_heading(doc,'3.1. Bài toán, dữ liệu và biểu diễn',2)
    add_p(doc,f'Dữ liệu cục bộ diabetes.csv có {ds["rows"]} bệnh nhân, 8 đặc trưng số và Outcome nhị phân. Một quan sát là x=[Pregnancies, Glucose, BloodPressure, SkinThickness, Insulin, BMI, DiabetesPedigreeFunction, Age]. Mục tiêu: với bệnh nhân chưa thấy, dự đoán y=0 hoặc y=1. Tập train có {ds["train_rows"]} dòng, test có {ds["test_rows"]} dòng.')
    add_table(doc,pd.DataFrame([['Pregnancies','Số','Số lần mang thai'],['Glucose','Số','Nồng độ glucose'],['BloodPressure','Số','Huyết áp tâm trương'],['SkinThickness','Số','Độ dày nếp gấp da'],['Insulin','Số','Insulin huyết thanh'],['BMI','Số','Chỉ số khối cơ thể'],['DiabetesPedigreeFunction','Số','Chỉ số tiền sử gia đình'],['Age','Số','Tuổi'],['Outcome','Nhãn 0/1','Kết quả chẩn đoán']],columns=['Đặc trưng','Kiểu','Ý nghĩa']))
    add_heading(doc,'3.2. Ba biểu đồ phân phối và giải thích',2)
    add_image(doc,DIAG/'charts/outcome_distribution.png','Hình 1. Phân phối Outcome: lớp 0 nhiều hơn lớp 1, vì vậy cần nhìn Precision/Recall/F1 ngoài Accuracy.')
    add_image(doc,DIAG/'charts/glucose_distribution.png','Hình 2. Nhóm Outcome=1 dịch về vùng Glucose cao hơn; đây là tín hiệu phân biệt mạnh nhưng vẫn chồng lấn.')
    add_image(doc,DIAG/'charts/bmi_distribution.png','Hình 3. BMI của nhóm dương tính có xu hướng cao hơn, song phân phối chồng lấn nên không thể dùng một ngưỡng BMI đơn lẻ.')
    add_heading(doc,'3.3. Năm mô hình và nguyên lý',2)
    add_p(doc,'Logistic Regression học trọng số tuyến tính và xác suất qua sigmoid; dễ diễn giải nhưng biên quyết định tuyến tính. KNN bỏ phiếu từ các hàng xóm và nhạy với khoảng cách/scale. SVM tìm biên có lề lớn, mạnh với dữ liệu vừa nhưng khó giải thích. Decision Tree chia không gian theo tiêu chí impurity, dễ đọc nhưng dễ overfit. Random Forest tổng hợp nhiều cây bootstrap và chọn ngẫu nhiên đặc trưng, giảm phương sai nhưng nặng hơn và ít diễn giải trực tiếp.')
    add_heading(doc,'3.4. Độ đo',2)
    add_p(doc,'Accuracy đo tỷ lệ đúng toàn bộ; Precision đo độ tin cậy của cảnh báo dương; Recall đo tỷ lệ bệnh nhân dương được phát hiện; F1 cân bằng Precision–Recall; ROC-AUC đo khả năng xếp hạng dương/âm trên mọi ngưỡng. Trong sàng lọc, Recall quan trọng để hạn chế bỏ sót, nhưng F1 được dùng làm tiêu chí chính nhằm tránh cảnh báo giả quá nhiều. Ma trận nhầm lẫn mô tả cụ thể TN, FP, FN, TP.')
    add_heading(doc,'3.5. Kết quả thí nghiệm 1 – so sánh mô hình',2); add_table(doc,dr)
    add_p(doc,f'Baseline Accuracy={ds["baseline_accuracy"]:.4f}. Random Forest đứng đầu theo F1={ds["best_metrics"]["F1"]:.4f} và ROC-AUC={ds["best_metrics"]["ROC_AUC"]:.4f}, đồng thời Accuracy={ds["best_metrics"]["Accuracy"]:.4f}. Ma trận nhầm lẫn [[90,10],[11,43]] cho thấy 11 ca dương bị bỏ sót và 10 cảnh báo giả. Mô hình cải thiện rõ so với baseline.')
    add_image(doc,DIAG/'charts/model_comparison.png','Hình 4. So sánh năm độ đo của 5 mô hình phân loại.')
    add_image(doc,DIAG/'charts/best_confusion_matrix.png','Hình 5. Ma trận nhầm lẫn của Random Forest.')
    add_heading(doc,'3.6. Thí nghiệm 2 – siêu tham số',2)
    add_p(doc,'Câu hỏi: độ sâu tối đa của Random Forest ảnh hưởng thế nào đến F1? Chỉ thay max_depth, giữ split và các cài đặt khác cố định.'); add_table(doc,dh)
    add_p(doc,'Không giới hạn depth cho F1 cao nhất 0,8113 trong thí nghiệm phụ, nhưng mô hình depth=8 được giữ trong so sánh chính để kiểm soát độ phức tạp; chênh lệch nhỏ cho thấy cần cross-validation nếu tối ưu tiếp.')
    add_heading(doc,'3.7. Thí nghiệm 3 – biểu diễn',2)
    add_p(doc,'Câu hỏi: scale và chọn đặc trưng có thay đổi KNN hay không?'); add_table(doc,dx)
    add_p(doc,'Tập bốn đặc trưng Glucose, Insulin, BMI, Age sau chuẩn hóa đạt F1 cao nhất trong thí nghiệm này. Kết quả unscaled tốt hơn scaled trên split cụ thể là bằng chứng thực nghiệm, không phủ nhận nguyên lý KNN nhạy scale; cần đánh giá chéo trước kết luận tổng quát.')
    add_heading(doc,'3.8. Demo ba ca và ứng dụng',2); add_table(doc,demo_d)
    add_p(doc,'Web chạy ở cổng 8001; Flet dùng chung best_model.pkl. Giao diện hiển thị xác suất và cảnh báo y khoa. Ba ca cho thấy pipeline nhận đầu vào mới, tạo đúng DataFrame theo thứ tự đặc trưng rồi dự đoán.')
    add_heading(doc,'4. HỆ 2 – DỰ ĐOÁN GIÁ NHÀ',1)
    add_heading(doc,'4.1. Bài toán, dữ liệu và biểu diễn',2)
    add_p(doc,f'Dữ liệu vietnam_housing_dataset.csv có {hs["raw_rows"]} quan sát; sau lọc percentile 5–95 của Price ({hs["price_bounds"][0]:.1f}–{hs["price_bounds"][1]:.1f} tỷ) và Area ({hs["area_bounds"][0]:.1f}–{hs["area_bounds"][1]:.1f} m²) còn {hs["rows_after_outlier_filter"]} dòng. Tập train/test: {hs["train_rows"]}/{hs["test_rows"]}. Address bị loại vì chuỗi địa chỉ cardinality cao dễ ghi nhớ mẫu và làm one-hot quá lớn. Sáu số được điền median rồi chuẩn hóa; bốn danh mục được điền mode rồi one-hot với handle_unknown=ignore.')
    add_table(doc,pd.DataFrame([['Area','Số','Diện tích m²'],['Frontage','Số','Mặt tiền m'],['Access Road','Số','Độ rộng đường vào'],['Floors','Số','Số tầng'],['Bedrooms','Số','Số phòng ngủ'],['Bathrooms','Số','Số phòng tắm'],['House direction','Danh mục','Hướng nhà'],['Balcony direction','Danh mục','Hướng ban công'],['Legal status','Danh mục','Tình trạng pháp lý'],['Furniture state','Danh mục','Nội thất'],['Price','Đích số','Giá tỷ VNĐ']],columns=['Đặc trưng','Kiểu','Ý nghĩa']))
    add_heading(doc,'4.2. Ba biểu đồ phân phối và giải thích',2)
    add_image(doc,HOUSE/'charts/price_distribution.png','Hình 6. Giá sau lọc vẫn tập trung ở vùng thấp–trung bình và lệch phải; sai số tuyệt đối phù hợp để diễn giải bằng tỷ VNĐ.')
    add_image(doc,HOUSE/'charts/area_distribution.png','Hình 7. Diện tích tập trung quanh nhóm nhà vừa; vùng diện tích lớn ít mẫu hơn nên dự đoán kém ổn định hơn.')
    add_image(doc,HOUSE/'charts/bedrooms_distribution.png','Hình 8. Số phòng ngủ là biến rời rạc, tập trung ở một số mức phổ biến; KDE chỉ dùng gợi ý xu hướng.')
    add_heading(doc,'4.3. Năm mô hình và độ đo',2)
    add_p(doc,'Linear Regression học quan hệ tuyến tính; Ridge thêm L2 để co trọng số; Decision Tree học các vùng giá phi tuyến; Random Forest lấy trung bình nhiều cây để giảm phương sai; Gradient Boosting xây cây tuần tự để sửa residual. MAE là sai lệch tuyệt đối trung bình; MSE phạt mạnh lỗi lớn; RMSE trở lại đơn vị tỷ; R² là phần phương sai được giải thích; MAPE là sai số phần trăm trung bình.')
    add_heading(doc,'4.4. Kết quả thí nghiệm 1 – so sánh mô hình',2); add_table(doc,hr)
    add_p(doc,f'Baseline có MAE={hs["baseline"]["MAE"]:.4f}, RMSE={hs["baseline"]["RMSE"]:.4f}, R²≈{hs["baseline"]["R2"]:.4f}. Random Forest tốt nhất: MAE={hs["best_metrics"]["MAE"]:.4f} tỷ, RMSE={hs["best_metrics"]["RMSE"]:.4f} tỷ, R²={hs["best_metrics"]["R2"]:.4f}, MAPE={hs["best_metrics"]["MAPE"]*100:.2f}%. Mô hình cây nắm quan hệ phi tuyến tốt hơn hai mô hình tuyến tính, nhưng R² còn thấp do thiếu vị trí chính xác và thuộc tính thị trường.')
    add_image(doc,HOUSE/'charts/model_comparison.png','Hình 9. MAE và RMSE của năm mô hình hồi quy; thấp hơn là tốt hơn.')
    add_heading(doc,'4.5. Thí nghiệm 2 – siêu tham số',2)
    add_p(doc,'Câu hỏi: max_depth nào cân bằng underfit và overfit cho Random Forest?'); add_table(doc,hh)
    add_p(doc,'Depth=16 tốt nhất trong các giá trị thử. Depth=8 còn underfit, trong khi không giới hạn làm giảm chất lượng test nhẹ, phù hợp dấu hiệu tăng phương sai.')
    add_heading(doc,'4.6. Thí nghiệm 3 – biểu diễn',2)
    add_p(doc,'Câu hỏi: thêm biến phân loại và rút gọn đặc trưng ảnh hưởng thế nào?'); add_table(doc,hx)
    add_p(doc,'Numeric + categorical tốt hơn numeric-only, chứng tỏ pháp lý, nội thất và hướng bổ sung thông tin. Biểu diễn compact kém nhất vì loại bỏ mặt tiền, đường vào và biến danh mục. Tuy vậy địa chỉ bị bỏ làm mất tín hiệu vị trí rất quan trọng.')
    add_heading(doc,'4.7. Demo ba ca và ứng dụng',2); add_table(doc,demo_h)
    add_p(doc,'Web chạy cổng 8002 và giao diện responsive dùng được trên trình duyệt điện thoại. Ứng dụng Flet cung cấp client mobile/desktop. Pipeline tự điền giá trị thiếu và one-hot danh mục lạ an toàn.')
    add_heading(doc,'5. PHÂN TÍCH BIỂU DIỄN VÀ PHẢN TƯ',1)
    add_p(doc,'Vector đặc trưng phù hợp vì dữ liệu là bảng cố định và các mô hình truyền thống nhận đầu vào theo hàng. Nó bảo toàn các phép đo đã chọn nhưng bỏ mất quan hệ thời gian, không gian và ngữ cảnh. Cùng bài toán có thể biểu diễn dưới dạng ảnh (ảnh y khoa/ảnh nhà), chuỗi (lịch sử khám/giá theo thời gian), graph (bệnh–triệu chứng hoặc nhà–khu vực–tiện ích), hay embedding học từ văn bản/ảnh. Khi biểu diễn đổi, kiến trúc học, dữ liệu cần thiết và khả năng giải thích cũng đổi.')
    add_p(doc,'Phần “thông minh” hợp lý là khả năng rút ra mẫu thống kê từ dữ liệu và khái quát cho đầu vào chưa thấy. Giới hạn gồm dữ liệu có thể thiên lệch, thiếu biến, drift theo thời gian, không suy luận nhân quả, không tự thu thập phản hồi và không đảm bảo an toàn quyết định. Mô hình đã huấn luyện không đồng nghĩa hệ thống hoàn chỉnh; cần giao diện, kiểm tra dữ liệu, pipeline đồng nhất, giám sát và con người chịu trách nhiệm.')
    add_heading(doc,'6. TRIỂN KHAI, TÁI LẬP VÀ KIỂM THỬ',1)
    add_p(doc,'Môi trường Python dùng pandas, NumPy, Matplotlib, Seaborn, scikit-learn, joblib, FastAPI, Uvicorn và Flet. Chạy train_model.py trong từng thư mục để tái tạo mô hình, hình và CSV. Chạy web_app.py để mở dịch vụ; chạy flet run mobile_app.py để demo mobile/desktop. README.md chứa lệnh cụ thể. Các API có /health và /api/predict; model path được xác định tương đối theo __file__ nên không phụ thuộc thư mục chạy.')
    add_heading(doc,'7. HẠN CHẾ, ĐẠO ĐỨC VÀ HƯỚNG PHÁT TRIỂN',1)
    add_p(doc,'Chẩn đoán: phải ưu tiên an toàn, hiệu chỉnh xác suất, kiểm tra công bằng theo nhóm, xác thực ngoài và đặt bác sĩ trong vòng quyết định. Giá nhà: cần tọa độ/geocoding, thời gian giao dịch, chất lượng xây dựng, tiện ích, phân vùng địa lý và dữ liệu giao dịch thực. Cả hai nên dùng cross-validation, tuning chỉ trên train/validation, theo dõi drift và version hóa dữ liệu/mô hình.')
    add_heading(doc,'8. KẾT LUẬN',1)
    add_p(doc,'Bài làm đã hoàn thành hai pipeline đầu-cuối, mỗi pipeline có ba biểu đồ phân phối, baseline, năm mô hình, năm độ đo, ba thí nghiệm, mô hình cuối, ba ca demo và ứng dụng web/mobile. Random Forest là lựa chọn tốt nhất cho cả hai bộ dữ liệu theo tiêu chí đã định. Kết quả minh họa rõ triết lý Understand → Represent → Implement → Experiment → Evaluate → Apply.')
    add_heading(doc,'TÀI LIỆU THAM KHẢO',1)
    for t in ['[1] Đinh Quế Trần, Intelligent System Development – Assignment 01: From Data Representation to a First Intelligent System (PDF trong docs_assignment_01_2).','[2] Đinh Quế Trần, Intelligent System Development – Slide 01 (PDF trong docs_assignment_01_2).','[3] Scikit-learn API được sử dụng trong mã nguồn cục bộ.','[4] diabetes.csv và vietnam_housing_dataset.csv – bản dữ liệu cục bộ dùng để tái lập. Cần điền URL nguồn công khai chính xác trước khi nộp nếu giảng viên yêu cầu.']:
        add_p(doc,t)
    add_heading(doc,'PHỤ LỤC A – CHECKLIST',1)
    for t in ['✓ Hai bài toán và hệ thống được định nghĩa','✓ Hai sơ đồ pipeline dạng tuyến tính','✓ Mô tả dữ liệu và vector đặc trưng','✓ Baseline cho mỗi hệ','✓ 5 mô hình cho mỗi hệ','✓ 5 độ đo cho mỗi hệ','✓ 3 thí nghiệm có kiểm soát cho mỗi hệ','✓ 3 biểu đồ phân phối cho mỗi hệ','✓ 3 ca demo cho mỗi hệ','✓ Web FastAPI và mobile Flet','✓ Notebook chạy từ đầu đến cuối','✓ README hướng dẫn tái lập','□ Điền họ tên/lớp/mã SV và đổi tên file','□ Xác nhận URL nguồn dataset']:
        add_p(doc,t)
    doc.save(OUT_DOCX)


def pdf_text_page(pdf, title, paragraphs):
    fig=plt.figure(figsize=(8.27,11.69)); ax=fig.add_axes([.08,.06,.84,.88]); ax.axis('off')
    ax.text(.5,.98,title,ha='center',va='top',fontsize=17,fontweight='bold',color='#17365d')
    y=.91
    for para in paragraphs:
        wrapped=textwrap.wrap(para, width=95)
        ax.text(0,y,'\n'.join(wrapped),va='top',fontsize=10.5,linespacing=1.4)
        y-=.035*len(wrapped)+.025
        if y<.05: break
    pdf.savefig(fig); plt.close(fig)
def pdf_image_page(pdf,title,paths):
    fig,axes=plt.subplots(len(paths),1,figsize=(8.27,11.69)); axes=[axes] if len(paths)==1 else axes
    fig.suptitle(title,fontsize=16,fontweight='bold',color='#17365d')
    for ax,p in zip(axes,paths): ax.imshow(plt.imread(p)); ax.axis('off')
    plt.tight_layout(rect=[0,.02,1,.96]); pdf.savefig(fig); plt.close(fig)
def pdf_table_page(pdf,title,df):
    fig,ax=plt.subplots(figsize=(11.69,8.27)); ax.axis('off'); ax.set_title(title,fontsize=16,fontweight='bold',pad=20,color='#17365d')
    fmt=df.copy()
    for c in fmt.columns:
        if pd.api.types.is_float_dtype(fmt[c]): fmt[c]=fmt[c].map(lambda x:f'{x:.4f}')
    table=ax.table(cellText=fmt.values,colLabels=fmt.columns,loc='center',cellLoc='center'); table.auto_set_font_size(False); table.set_fontsize(9); table.scale(1,1.6)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)
def build_pdf():
    dr=pd.read_csv(DIAG/'model_results.csv'); hr=pd.read_csv(HOUSE/'model_results.csv')
    with PdfPages(OUT_PDF) as pdf:
        pdf_text_page(pdf,'BÁO CÁO ASSIGNMENT 01',['XÂY DỰNG HAI HỆ THỐNG HỌC MÁY TRÊN WEB VÀ MOBILE','Họ tên: ....................................   Lớp: ............   Mã SV: ............','Hệ 1: Hỗ trợ chẩn đoán nguy cơ tiểu đường','Hệ 2: Dự đoán giá nhà Việt Nam','Giảng viên: PGS.TS. Đinh Quế Trần'])
        pdf_text_page(pdf,'1. Cơ sở lý thuyết',['Hệ thống đầy đủ: Input → Representation → Preprocessing → Model → Prediction → Output. Dữ liệu được chia train/test 80/20; baseline xác nhận mô hình học được thông tin hữu ích.','Phân loại dùng Accuracy, Precision, Recall, F1, ROC-AUC và ma trận nhầm lẫn. Hồi quy dùng MAE, MSE, RMSE, R², MAPE. Mỗi hệ có thí nghiệm so sánh mô hình, siêu tham số và biểu diễn.'])
        pdf_image_page(pdf,'2. Ba phân phối – chẩn đoán',[DIAG/'charts/outcome_distribution.png',DIAG/'charts/glucose_distribution.png',DIAG/'charts/bmi_distribution.png'])
        pdf_table_page(pdf,'3. Kết quả 5 mô hình chẩn đoán',dr)
        pdf_image_page(pdf,'4. Đánh giá chẩn đoán',[DIAG/'charts/model_comparison.png',DIAG/'charts/best_confusion_matrix.png'])
        pdf_text_page(pdf,'5. Kết luận hệ chẩn đoán',['Random Forest đạt Accuracy 0,8636; Precision 0,8113; Recall 0,7963; F1 0,8037; ROC-AUC 0,9483, vượt baseline Accuracy 0,6494. Ma trận nhầm lẫn: TN=90, FP=10, FN=11, TP=43.','Hạn chế: vector không chứa bệnh sử đầy đủ và kết quả chỉ hỗ trợ học tập, không thay bác sĩ. Web chạy cổng 8001; mobile dùng Flet.'])
        pdf_image_page(pdf,'6. Ba phân phối – giá nhà',[HOUSE/'charts/price_distribution.png',HOUSE/'charts/area_distribution.png',HOUSE/'charts/bedrooms_distribution.png'])
        pdf_table_page(pdf,'7. Kết quả 5 mô hình giá nhà',hr)
        pdf_image_page(pdf,'8. Đánh giá giá nhà',[HOUSE/'charts/model_comparison.png'])
        pdf_text_page(pdf,'9. Kết luận hệ giá nhà',['Random Forest đạt MAE 1,2833 tỷ; MSE 2,5515; RMSE 1,5974 tỷ; R² 0,2869; MAPE 25,33%, tốt hơn baseline RMSE 1,8918 tỷ.','Biểu diễn numeric + categorical tốt hơn chỉ numeric; max_depth=16 tốt nhất trong thử nghiệm. Hạn chế lớn là thiếu vị trí chính xác, thời điểm và chất lượng xây dựng. Web chạy cổng 8002; mobile dùng Flet.'])
        pdf_text_page(pdf,'10. Phản tư và checklist',['Trí tuệ nằm ở khả năng học quan hệ thống kê và khái quát cho đầu vào mới; mô hình không phải toàn bộ hệ thống. Vector đặc trưng bảo toàn các trường có cấu trúc nhưng làm mất thời gian, không gian, ảnh và quan hệ.','Đã hoàn thành: 2 hệ thống; 3 biểu đồ/hệ; baseline; 5 mô hình/hệ; 5 độ đo/hệ; 3 thí nghiệm/hệ; 3 demo/hệ; web; mobile; notebook; README.','Trước khi nộp: điền họ tên, lớp, mã sinh viên; đổi tên A01_04_tenho.123.PDF; xác nhận URL nguồn dataset.'])


if __name__=='__main__':
    build_notebooks(); build_docx(); build_pdf()
    print(OUT_DOCX); print(OUT_PDF)
