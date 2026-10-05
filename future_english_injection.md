# Adding English Translations Later — Batch Method

Use this when/if you decide to add English `question.en` and `description.en` fields to the existing Bangla-only dataset.

## Why This Works

The schema uses nested objects:
```json
{
  "question": { "bn": "..." },
  "description": { "bn": "..." }
}
```

Adding English is just inserting into existing entries — no schema break.

## Batch Translation Script

```python
import json, os
from google import genai

client = genai.Client(api_key="YOUR_GEMINI_KEY")

with open("full_merged.json") as f:
    data = json.load(f)

batch = []
for i, entry in enumerate(data):
    batch.append(entry)
    
    # Translate in batches of 10
    if len(batch) == 10 or i == len(data) - 1:
        texts = [e["question"]["bn"] + "\n---\n" + e["description"]["bn"] for e in batch]
        prompt = (
            "Translate the following Bangla question+explanation pairs to English. "
            "Return as JSON array: [{\"question_en\": \"...\", \"description_en\": \"...\"}]\n\n"
            + "\n\n===\n\n".join(texts)
        )
        response = client.models.generate_content(model="gemini-2.5-flash", contents=[prompt])
        
        try:
            translations = json.loads(response.text)
            for j, t in enumerate(translations):
                batch[j]["question"]["en"] = t["question_en"]
                batch[j]["description"]["en"] = t["description_en"]
        except:
            print(f"Batch {i//10} failed, manual check needed")
        
        batch = []

with open("full_merged_en.json", "w") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
```

## Estimate

~3 hours for 2000 entries using Gemini 2.5 Flash. Cost near zero.
