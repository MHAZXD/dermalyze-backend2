import io
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torchvision import models, transforms


# تقليل استهلاك CPU وتحسين استقرار Render
torch.set_num_threads(2)


CLASS_NAMES = [
    "Acne",
    "Eczema",
    "Fungal infection",
    "Melanoma",
    "Psoriasis",
    "Viral infection",
]


MODEL_PATH = Path(__file__).with_name(
    "best_skin_model.pth"
)


DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


def build_model() -> nn.Module:
    model = models.efficientnet_b2(
        weights=None
    )

    in_features = model.classifier[1].in_features

    model.classifier = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, 256),
        nn.ReLU(),
        nn.Dropout(0.2),
        nn.Linear(
            256,
            len(CLASS_NAMES),
        ),
    )

    return model


if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Model file not found: {MODEL_PATH}. "
        "Copy best_skin_model.pth into the backend folder."
    )


# تحميل النموذج مرة واحدة عند تشغيل السيرفر
model = build_model()

model.load_state_dict(
    torch.load(
        MODEL_PATH,
        map_location=DEVICE,
    )
)

model.to(DEVICE)
model.eval()


transform = transforms.Compose([
    transforms.Resize((260, 260)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225],
    ),
])


def predict_image(image_bytes: bytes) -> dict:
    image = Image.open(
        io.BytesIO(image_bytes)
    ).convert("RGB")

    tensor = transform(image)
    tensor = tensor.unsqueeze(0).to(DEVICE)

    # Test-Time Augmentation:
    # التنبؤ بالصورة الأصلية والصورة المقلوبة أفقيًا
    flipped_tensor = torch.flip(
        tensor,
        dims=[3],
    )

    # inference_mode أسرع وأخف من no_grad أثناء التنبؤ
    with torch.inference_mode():
        original_output = model(tensor)

        flipped_output = model(
            flipped_tensor
        )

        original_probs = torch.softmax(
            original_output,
            dim=1,
        )

        flipped_probs = torch.softmax(
            flipped_output,
            dim=1,
        )

        # حساب متوسط احتمالات الصورتين
        final_probs = (
            original_probs + flipped_probs
        ) / 2

        confidence, prediction = torch.max(
            final_probs,
            dim=1,
        )

    return {
        "condition": CLASS_NAMES[
            prediction.item()
        ],
        "confidence": round(
            float(confidence.item() * 100),
            2,
        ),
    }