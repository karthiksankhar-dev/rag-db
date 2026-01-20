import pandas as pd
from huggingface_hub import list_models

# Define tasks you want (Hugging Face pipeline tags)
tasks = {
    "prediction_forecasting": "time-series-forecasting",
    "classification": "text-classification",
    "decision_making": "reinforcement-learning",
    "image_video": "image-classification",
    "nlp_text": "fill-mask"  # representative for NLP
}

results = []

# Loop through each task and get top 10 models
for task_name, task_tag in tasks.items():
    models = list_models(filter=task_tag, sort="downloads", direction=-1, limit=10)
    for model in models:
        results.append({
            "Task": task_name,
            "Model Name": model.modelId,
            "Downloads": model.downloads,
            "Likes": model.likes,
            "Pipeline Tag": model.pipeline_tag
        })

# Save to CSV
df = pd.DataFrame(results)
df.to_csv("top_models.csv", index=False)

print("✅ Top models saved to top_models.csv")
