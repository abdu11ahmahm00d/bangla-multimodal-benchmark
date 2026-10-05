import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from google import genai
from secrets_loader import key
GEMINI_KEY = key('Google AI Studio General')
client = genai.Client(api_key=GEMINI_KEY)

pages_dir = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\pages"
# Find all rendered page images
import glob

images = sorted(glob.glob(os.path.join(pages_dir, "*.png")))

print("Scanning pages for multimodal MCQ potential...\n")
candidates = []

for img_path in images:
    fname = os.path.basename(img_path)
    with open(img_path, "rb") as f:
        img_data = f.read()

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "This is a page from a Bangladeshi NCTB Class 9-10 textbook in Bangla. "
                "Analyze it for MULTIMODAL MCQ POTENTIAL (0-10): can a multiple-choice question "
                "be created from this page that requires BOTH the Bangla text AND a diagram/visual to answer?\n\n"
                "Return JSON only:\n"
                '{"score": 0-10, "has_diagram": bool, "diagram_type": "diagram/table/graph/formula/map/none", '
                '"reason": "one sentence why", "possible_question_topic": "brief topic"}',
                genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
            ],
        )
        result = response.text
        # Extract JSON
        try:
            data = json.loads(result.strip().strip("```json").strip("```").strip())
        except:
            data = {
                "score": 0,
                "has_diagram": False,
                "diagram_type": "none",
                "reason": "parse error",
            }

        candidates.append((fname, data["score"], data))
        print(
            f"{fname}: score={data['score']} diagram={data.get('has_diagram')} type={data.get('diagram_type')}"
        )

    except Exception as e:
        print(f"{fname}: ERROR {e}")

print("\n\n=== TOP CANDIDATES ===")
candidates.sort(key=lambda x: -x[1])
for fname, score, data in candidates[:6]:
    print(f"{fname}: score={score} | {data.get('reason', '')}")
    print(f"  Topic: {data.get('possible_question_topic', '')}")
    print()

# Save results
with open(os.path.join(pages_dir, "_scan_results.json"), "w", encoding="utf-8") as f:
    json.dump(
        [{"file": f, "score": s, "data": d} for f, s, d in candidates],
        f,
        indent=2,
        ensure_ascii=False,
    )
