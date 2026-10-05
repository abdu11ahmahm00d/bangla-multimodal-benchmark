import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

template_dir = (
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\template"
)
os.makedirs(template_dir, exist_ok=True)

wb = Workbook()
ws = wb.active
ws.title = "Questions"

# Headers
headers = [
    "id",
    "subject",
    "visual_type",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "ground_truth",
    "description",
    "image_file",
]

# Styling
header_font = Font(bold=True, color="FFFFFF", size=11)
header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
thin_border = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)
wrap = Alignment(vertical="top", wrap_text=True)

for col, h in enumerate(headers, 1):
    cell = ws.cell(row=1, column=col, value=h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = header_align
    cell.border = thin_border

# Sample data from our existing JSON
samples = [
    {
        "id": 1,
        "subject": "Chemistry",
        "visual_type": "diagram",
        "question": "চিত্র 8.17-এ প্রদর্শিত পরীক্ষাটি সম্পন্ন হওয়ার পর পানির তাপমাত্রার কী পরিবর্তন হবে এবং এটি কোন ধরনের প্রক্রিয়া?",
        "option_a": "জলের তাপমাত্রা বৃদ্ধি পায় এবং এটি একটি তাপোৎপাদী প্রক্রিয়া।",
        "option_b": "জলের তাপমাত্রা হ্রাস পায় এবং এটি একটি তাপহারী প্রক্রিয়া।",
        "option_c": "জলের তাপমাত্রার কোনো পরিবর্তন হয় না।",
        "option_d": "দ্রবণটি বর্ণহীন হয়।",
        "ground_truth": "B",
        "description": "A ভুল কারণ, অ্যামোনিয়াম ক্লোরাইড পানিতে দ্রবীভূত হলে পানির তাপমাত্রা হ্রাস পায়, বৃদ্ধি পায় না এবং এটি তাপহারী প্রক্রিয়া, তাপোৎপাদী নয়। B সঠিক কারণ, চিত্র 8.17-এ অ্যামোনিয়াম ক্লোরাইড পানিতে দ্রবীভূত করার পরীক্ষা দেখানো হয়েছে। অ্যামোনিয়াম ক্লোরাইড পানিতে দ্রবীভূত হলে পানির তাপমাত্রা হ্রাস পায় এবং এটি একটি তাপহারী প্রক্রিয়া। C ভুল কারণ, অ্যামোনিয়াম ক্লোরাইড পানিতে দ্রবীভূত হলে তাপমাত্রার পরিবর্তন হয় (হ্রাস পায়)। D ভুল কারণ, প্রশ্নটি তাপমাত্রার পরিবর্তন ও প্রক্রিয়া সম্পর্কিত, দ্রবণের বর্ণ সম্পর্কিত নয়।",
        "image_file": "Chemistry_page_207.png",
    },
    {
        "id": 2,
        "subject": "Biology",
        "visual_type": "table",
        "question": "যদি কোনো খাদ্যে ১০ গ্রাম আমিষ এবং ৫ গ্রাম চর্বি থাকে, তাহলে মোট কত খাদ্য ক্যালরি পাওয়া যাবে?",
        "option_a": "৬০ খাদ্য ক্যালরি",
        "option_b": "৫৫ খাদ্য ক্যালরি",
        "option_c": "৮৫ খাদ্য ক্যালরি",
        "option_d": "১৩৫ খাদ্য ক্যালরি",
        "ground_truth": "C",
        "description": "A ভুল কারণ, চর্বির সঠিক ক্যালরি মান (৯) ব্যবহার না করে ৪ ধরা হয়েছে। B ভুল কারণ, আমিষের পরিমাণকে ক্যালরি দ্বারা গুণ না করে সরাসরি যোগ করা হয়েছে। C সঠিক কারণ, ১ গ্রাম আমিষে ৪ ক্যালরি ও ১ গ্রাম চর্বিতে ৯ ক্যালরি। ১০ গ্রাম আমিষে ৪০ + ৫ গ্রাম চর্বিতে ৪৫ = মোট ৮৫ ক্যালরি। D ভুল কারণ, আমিষের সঠিক ক্যালরি মান ব্যবহার না করে চর্বির মান ধরা হয়েছে।",
        "image_file": "Biology_page_109.png",
    },
    {
        "id": 3,
        "subject": "Physics",
        "visual_type": "diagram",
        "question": "চিত্র 8.33 এর আলোকে প্রতিফলন কোণের মান কত?",
        "option_a": "60°",
        "option_b": "90°",
        "option_c": "30°",
        "option_d": "120°",
        "ground_truth": "C",
        "description": "A ভুল কারণ, চিত্রে 60° হলো আপতিত রশ্মি ও দর্পণ পৃষ্ঠের মধ্যবর্তী কোণ। B ভুল কারণ, 90° হলো অভিলম্ব ও দর্পণ পৃষ্ঠের মধ্যবর্তী কোণ। C সঠিক কারণ, আপতন কোণ = 90° - 60° = 30°। প্রতিফলনের সূত্রানুযায়ী, আপতন কোণ = প্রতিফলন কোণ = 30°। D ভুল কারণ, 120° এই চিত্রের আলোকে প্রতিফলনের সূত্রানুযায়ী সঠিক নয়।",
        "image_file": "Physics_page_245.png",
    },
]

# Column width hints
widths = [6, 12, 12, 50, 30, 30, 30, 30, 12, 60, 25]
for col, w in enumerate(widths, 1):
    ws.column_dimensions[chr(64 + col)].width = w

# Write data
for row_idx, s in enumerate(samples, 2):
    vals = [
        s["id"],
        s["subject"],
        s["visual_type"],
        s["question"],
        s["option_a"],
        s["option_b"],
        s["option_c"],
        s["option_d"],
        s["ground_truth"],
        s["description"],
        s["image_file"],
    ]
    for col, v in enumerate(vals, 1):
        cell = ws.cell(row=row_idx, column=col, value=v)
        cell.alignment = wrap
        cell.border = thin_border

# Freeze top row
ws.freeze_panes = "A2"

# Add a "Notes" sheet
ws2 = wb.create_sheet("Instructions")
instructions = [
    ["HOW TO FILL THIS TEMPLATE"],
    [""],
    ["1. id: Leave blank (we assign numbers)"],
    ["2. subject: Physics / Chemistry / Biology / Math / etc."],
    ["3. visual_type: diagram / table / graph / formula / map"],
    ["4. question: Write the Bangla question exactly as it should appear"],
    ["5. option_a / b / c / d: Write the full option text in Bangla"],
    ["6. ground_truth: A, B, C, or D (the correct one)"],
    ["7. description: Explain in Bangla why each option is right or wrong"],
    ["8. image_file: Name your image file (e.g., physics_001.png)"],
    [""],
    ["IMPORTANT RULES"],
    ["- Save your image files in a folder called images/"],
    ["- Put the exact filename in image_file column"],
    ["- Submit both the XLSX file and the images/ folder together"],
    ["- One question per row"],
    ["- Do NOT change the column headers"],
]

for row_idx, row_data in enumerate(instructions, 1):
    for col, val in enumerate(row_data, 1):
        cell = ws2.cell(row=row_idx, column=col, value=val)
        cell.font = Font(bold=row_idx <= 1, size=12 if row_idx <= 1 else 10)

ws2.column_dimensions["A"].width = 80

xlsx_path = os.path.join(template_dir, "abdullah_template.xlsx")
wb.save(xlsx_path)
print(f"Template saved: {xlsx_path}")
print(f"3 sample rows populated")
