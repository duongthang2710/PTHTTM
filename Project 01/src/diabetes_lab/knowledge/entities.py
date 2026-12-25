"""Resolve curated equivalents within a type, after the extraction review."""
from .schema import entity_key

# The first spelling determines the display name. Never merge by fuzzy score.
GROUPS = {
    "Disease": [
        *[
            [f"Đái tháo đường tuýp {number}"] + [
                f"{prefix}{disease} {tag} {number}"
                for prefix in ("", "Bệnh ")
                for disease in ("Đái tháo đường", "Tiểu đường")
                for tag in ("tuýp", "type", "týp", "tip")
            ]
            for number in (1, 2)
        ],
        ["Đái tháo đường", "Tiểu đường"],
        ["Tăng huyết áp", "Cao huyết áp", "Huyết áp cao"],
        ["Hạ đường huyết", "Hạ glucose máu"],
        ["Suy thượng thận", "Suy tuyến thượng thận"],
        ["Suy thận mạn", "Suy thận mạn tính"],
        ["Bệnh võng mạc do tiểu đường", "Bệnh võng mạc tiểu đường"],
        ["Bệnh mạch vành", "Bệnh động mạch vành"],
        ["Đau tim", "Cơn đau tim"],
        ["Hôn mê nhiễm toan acid lactic", "Hôn mê nhiễm toan Lactic"],
        ["Bệnh võng mạc", "Bệnh lý võng mạc", "Các bệnh lý võng mạc"],
        ["Nhiễm toan ceton do đái tháo đường", "Nhiễm acid – ceton do đái tháo đường"],
    ],
    "Test": [
        ["HbA1c", "Xét nghiệm HbA1c", "Định lượng HbA1c"],
        ["Đường huyết lúc đói", "Xét nghiệm đường huyết lúc đói", "Đường huyết đói",
         "Glucose lúc đói", "Đường huyết lúc đói (FPG)"],
        ["Đường huyết bất kỳ", "Xét nghiệm đường huyết ở thời điểm bất kỳ",
         "Đường huyết ở thời điểm bất kỳ", "Glucose ngẫu nhiên"],
        ["Glucose huyết tương sau 2 giờ làm nghiệm pháp dung nạp glucose đường uống",
         "Xét nghiệm glucose huyết tương ở thời điểm sau 2 giờ làm nghiệm pháp dung nạp glucose đường uống",
         "Xét nghiệm glucose huyết tương ở thời điểm sau 2 giờ làm nghiệm pháp dung nạp glucose đường uống (OGTT)"],
        ["Nghiệm pháp dung nạp glucose (OGTT)", "Xét nghiệm dung nạp glucose đường uống"],
        ["Đường huyết bình thường lúc đói", "Mức đường huyết bình thường khi đói"],
    ],
    "RiskFactor": [
        ["Thừa cân, béo phì", "Thừa cân hoặc béo phì", "Thừa cân hay béo phì"],
        ["Kháng insulin", "Đề kháng insulin"],
        ["Ít hoạt động thể lực", "Ít vận động", "Lối sống ít vận động"],
        ["Tăng huyết áp", "Huyết áp cao"],
        ["Tiền sử gia đình mắc bệnh tiểu đường", "Tiền sử gia đình có người mắc bệnh tiểu đường",
         "Tiền sử gia đình mắc tiểu đường"],
        ["Trên 40 tuổi", "Độ tuổi trên 40"],
        ["Hút thuốc lá", "Hút thuốc"],
    ],
    "Symptom": [
        ["Tiểu nhiều", "Đi tiểu nhiều"], ["Nhìn mờ", "Thị lực mờ", "Mờ mắt"],
        ["Mệt mỏi", "Mệt"], ["Khát nhiều", "Khát nước nhiều"],
        ["Vết thương lâu lành", "Lâu lành vết thương", "Vết thương khó lành"],
        ["Đi tiểu thường xuyên", "Đi tiểu nhiều lần"],
    ],
    "Lifestyle": [
        ["Tập thể dục", "Luyện tập thể dục", "Tập luyện thể dục"],
        ["Không hút thuốc lá", "Không hút thuốc"], ["Bỏ hút thuốc", "Bỏ thuốc lá"],
        ["Chế độ ăn", "Chế độ ăn uống"], ["Dầu ô liu", "Dầu olive", "Dầu oliu"],
        ["Đậu phộng", "Lạc"], ["Hạt óc chó", "Quả óc chó"], ["Bơi", "Bơi lội"],
        ["Vận động thể lực", "Hoạt động thể chất"], ["Thay đổi lối sống", "Điều chỉnh lối sống"],
        ["Quản lý căng thẳng", "Kiểm soát căng thẳng"],
    ],
    "Drug": [["Gliclazide", "Gliclazid"]],
    "SideEffect": [["Mày đay", "Nổi mày đay"]],
}

NAMES = {
    entity_key(alias, kind): names[0]
    for kind, groups in GROUPS.items()
    for names in groups
    for alias in names
}


def resolve(name, kind):
    preferred = NAMES.get(entity_key(name, kind), name)
    return entity_key(preferred, kind), preferred
