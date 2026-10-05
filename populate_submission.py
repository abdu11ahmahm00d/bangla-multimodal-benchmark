import sys, io, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from openpyxl import Workbook, load_workbook

template_path = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\template\abdullah_template.xlsx"
sub_dir = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\novice_pipeline\submissions\abdullah"
os.makedirs(os.path.join(sub_dir, "images"), exist_ok=True)

# Copy the 3 sample images
import shutil

src_images = (
    r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\abdullah_template\images"
)
for f in ["Chemistry_page_207.png", "Biology_page_109.png", "Physics_page_245.png"]:
    shutil.copy2(os.path.join(src_images, f), os.path.join(sub_dir, "images", f))

# Load the template, remove sample rows, write clean version
wb = load_workbook(template_path)
ws = wb.active
# Keep header row only, remove sample data
ws.delete_rows(2, ws.max_row)
wb.save(os.path.join(sub_dir, "abdullah.xlsx"))
print("Clean template ready for contributors")
