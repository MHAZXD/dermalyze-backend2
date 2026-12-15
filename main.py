import json
from typing import Annotated

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware

from model_service import predict_image
from questions import infer_cause, questions_for_disease


app = FastAPI(
    title="Dermalyze Backend",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "Dermalyze Backend",
    }


@app.post("/predict")
async def predict(
    file: Annotated[UploadFile, File(...)],
):
    try:
        image_bytes = await file.read()

        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="The uploaded image is empty.",
            )

        result = predict_image(image_bytes)

        condition = str(
            result.get("condition", "")
        ).strip()

        questions = questions_for_disease(condition)

        result["condition"] = condition
        result["questions"] = questions

        print(
            f"Predicted condition: {condition}"
        )
        print(
            f"Number of questions: {len(questions)}"
        )

        return result

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {error}",
        )


@app.post("/analyze")
async def analyze(
    file: Annotated[UploadFile, File(...)],
    answers: str = Form("{}"),
):
    try:
        image_bytes = await file.read()

        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="The uploaded image is empty.",
            )

        try:
            parsed_answers = json.loads(answers)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=400,
                detail="Answers must be valid JSON.",
            )

        if not isinstance(parsed_answers, dict):
            raise HTTPException(
                status_code=400,
                detail="Answers must be a JSON object.",
            )

        result = predict_image(image_bytes)

        condition = str(
            result.get("condition", "")
        ).strip()

        questions = questions_for_disease(condition)

        result["condition"] = condition
        result["answers"] = parsed_answers
        result["questions"] = questions
        result["contributing_factor"] = infer_cause(
            condition,
            parsed_answers,
        )

        print(
            f"Analyzed condition: {condition}"
        )
        print(
            f"Number of questions: {len(questions)}"
        )

        return result

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {error}",
        )