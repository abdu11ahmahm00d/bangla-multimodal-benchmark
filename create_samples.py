import sys, io, os, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from google import genai
from secrets_loader import key
GEMINI_KEY = key('Google AI Studio General')
client = genai.Client(api_key=GEMINI_KEY)

samples_dir = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\samples"
out_dir = r"C:\Users\YourName\Documents\3rd_paper\nctb_bangla\final_samples"
os.makedirs(out_dir, exist_ok=True)

images = [
    ("Chemistry_page_207.png", "Chemistry", "diagram", "Chemistry_page_207.png"),
    ("Biology_page_109.png", "Biology", "table", "Biology_page_109.png"),
    ("Physics_page_245.png", "Physics", "diagram", "Physics_page_245.png"),
]

all_samples = []
for fname, subject, vtype, rename in images:
    img_path = os.path.join(samples_dir, fname)
    with open(img_path, "rb") as f:
        img_data = f.read()

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            "You are creating a Bangla multimodal MCQ from this NCTB Class 9-10 textbook page. "
            "The question must require BOTH the Bangla text AND the visual (diagram/table) to answer.\n\n"
            "Return JSON ONLY:\n"
            "{\n"
            '  "id": "' + subject + '_001",\n'
            '  "subject": "' + subject + '",\n'
            '  "class": "9-10",\n'
            '  "source": "NCTB ' + subject + ' Class 9-10",\n'
            '  "visual_type": "' + vtype + '",\n'
            '  "question": {"bn": "question in Bangla (exact, from the page)"},\n'
            '  "options": {\n'
            '    "A": "option A",\n'
            '    "B": "option B",\n'
            '    "C": "option C",\n'
            '    "D": "option D"\n'
            "  },\n"
            '  "ground_truth": "correct letter",\n'
            '  "description": {\n'
            '    "bn": "Explain why each option is right/wrong in Bangla. Format: A is wrong because... B is wrong because... C is correct because... D is wrong because..."\n'
            "  }\n"
            "}",
            genai.types.Part.from_bytes(data=img_data, mime_type="image/png"),
        ],
    )
    result = response.text.strip()
    # Clean JSON
    if "```json" in result:
        result = result.split("```json")[1].split("```")[0]
    elif "```" in result:
        result = result.split("```")[1].split("```")[0]
    result = result.strip()

    try:
        sample = json.loads(result)
    except:
        sample = {
            "id": subject + "_001",
            "subject": subject,
            "error": "JSON parse failed",
            "raw": result[:200],
        }

    sample["image"] = rename
    all_samples.append(sample)
    print(f"{subject}: {sample.get('question', {}).get('bn', 'ERROR')[:60]}...")
    print(
        f"  GT={sample.get('ground_truth', '?')} | options: {list(sample.get('options', {}).keys())}"
    )
    print()

# Write final merged JSON
output = []
for i, s in enumerate(all_samples):
    entry = {
        "id": f"{s['subject']}_00{i + 1}",
        "subject": s["subject"],
        "class": "9-10",
        "source": f"NCTB {s['subject']} Class 9-10 (Bangla)",
        "image": s.get("image", f"{s['subject']}_page.png"),
        "visual_type": s.get("visual_type", "diagram"),
        "question": {"bn": s.get("question", {}).get("bn", "")},
        "options": s.get("options", {}),
        "ground_truth": s.get("ground_truth", ""),
        "description": {"bn": s.get("description", {}).get("bn", "")},
    }
    output.append(entry)

out_path = os.path.join(out_dir, "sample_questions.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"Saved {len(output)} sample questions to {out_path}")
print()
for s in output:
    print(f"{s['id']}: {s['question']['bn'][:70]}...")
