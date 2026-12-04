DISEASE_INFO = {
    "Acne": {
        "causes": [
            "Hormonal changes",
            "Excess oil production",
            "Bacteria (Cutibacterium acnes)",
            "Clogged pores",
        ],
    },
    "Eczema": {
        "causes": [
            "Genetic predisposition",
            "Allergic reactions",
            "Dry skin",
            "Immune system dysfunction",
        ],
    },
    "Psoriasis": {
        "causes": [
            "Autoimmune disorder",
            "Genetics",
            "Stress triggers",
            "Infections",
        ],
    },
    "Melanoma": {
        "causes": [
            "UV radiation exposure",
            "Genetic mutations",
            "Fair skin risk",
        ],
    },
    "Fungal infection": {
        "causes": [
            "Moist environment",
            "Poor hygiene",
            "Contagious contact",
            "Weak immune system",
        ],
    },
    "Viral infection": {
        "causes": [
            "Virus exposure",
            "Direct contact",
            "Weak immune system",
        ],
    },
}

QUESTIONS = {
    "itching": {
        "text": "Is the affected area itchy?",
        "arabic_text": "هل المنطقة المصابة تسبب حكة؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
    "pain": {
        "text": "Is there pain in the affected area?",
        "arabic_text": "هل يوجد ألم في المنطقة المصابة؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
    "spread": {
        "text": "Is the affected area spreading?",
        "arabic_text": "هل تنتشر المنطقة المصابة؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
    "moist": {
        "text": "Is the affected area moist or sweaty?",
        "arabic_text": "هل المنطقة المصابة رطبة أو متعرقة؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
    "family_history": {
        "text": "Do you have a family history of this condition?",
        "arabic_text": "هل يوجد تاريخ عائلي لهذه الحالة؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
    "chemical_exposure": {
        "text": "Have you used a new skincare product or chemical recently?",
        "arabic_text": "هل استخدمت مؤخرًا منتجًا جديدًا للبشرة أو مادة كيميائية؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
    "sun_exposure": {
        "text": "Have you had high sun exposure recently?",
        "arabic_text": "هل تعرضت للشمس لفترة طويلة مؤخرًا؟",
        "options": ["Yes", "No"],
        "arabic_options": ["نعم", "لا"],
    },
}

DISEASE_QUESTIONS = {
    "Acne": [
        "pain",
        "chemical_exposure",
    ],
    "Eczema": [
        "itching",
        "chemical_exposure",
        "family_history",
    ],
    "Psoriasis": [
        "family_history",
        "itching",
        "spread",
    ],
    "Melanoma": [
        "sun_exposure",
        "spread",
    ],
    "Fungal infection": [
        "moist",
        "spread",
        "itching",
    ],
    "Viral infection": [
        "spread",
        "pain",
    ],
}


def normalize_disease(disease: str) -> str:
    """
    توحيد اسم المرض القادم من المودل.
    يمنع اختلاف المسافات أو اختلاف الكتابة
    من التسبب في عدم العثور على الأسئلة.
    """

    if not isinstance(disease, str):
        return ""

    cleaned_disease = " ".join(
        disease.strip().split()
    )

    disease_aliases = {
        "acne": "Acne",
        "eczema": "Eczema",
        "psoriasis": "Psoriasis",
        "melanoma": "Melanoma",
        "fungal infection": "Fungal infection",
        "fungal": "Fungal infection",
        "viral infection": "Viral infection",
        "viral": "Viral infection",
    }

    return disease_aliases.get(
        cleaned_disease.lower(),
        cleaned_disease,
    )


def questions_for_disease(disease: str) -> list[dict]:
    """
    ترجع الأسئلة الخاصة بالمرض الذي صنفه المودل.
    """

    normalized_disease = normalize_disease(disease)

    question_keys = DISEASE_QUESTIONS.get(
        normalized_disease,
        [],
    )

    result = []

    for key in question_keys:
        question = QUESTIONS.get(key)

        if question is None:
            continue

        result.append(
            {
                "key": key,
                "text": question["text"],
                "arabicText": question["arabic_text"],
                "options": question["options"],
                "arabicOptions": question["arabic_options"],
            }
        )

    return result


def infer_cause(
    disease: str,
    answers: dict[str, str],
) -> str:
    """
    تحسب السبب المحتمل بناءً على المرض
    وإجابات المستخدم.
    """

    normalized_disease = normalize_disease(disease)
    info = DISEASE_INFO.get(normalized_disease)

    if info is None:
        return "Unknown"

    scores = {
        cause: 0.0
        for cause in info["causes"]
    }

    itching_answer = answers.get("itching")
    pain_answer = answers.get("pain")
    spread_answer = answers.get("spread")

    if itching_answer == "Yes":
        for cause in scores:
            scores[cause] += 0.5

    if pain_answer == "Yes":
        for cause in scores:
            scores[cause] += 0.5

    if spread_answer == "Yes":
        for cause in scores:
            scores[cause] += 1.0

    if normalized_disease == "Eczema":
        if answers.get("chemical_exposure") == "Yes":
            scores["Allergic reactions"] += 2.0

        if answers.get("family_history") == "Yes":
            scores["Genetic predisposition"] += 2.0

    elif normalized_disease == "Fungal infection":
        if answers.get("moist") == "Yes":
            scores["Moist environment"] += 3.0

        if answers.get("spread") == "Yes":
            scores["Contagious contact"] += 2.0

    elif normalized_disease == "Melanoma":
        if answers.get("sun_exposure") == "Yes":
            scores["UV radiation exposure"] += 3.0

    elif normalized_disease == "Acne":
        if answers.get("chemical_exposure") == "Yes":
            scores["Clogged pores"] += 2.0

        if answers.get("pain") == "Yes":
            scores[
                "Bacteria (Cutibacterium acnes)"
            ] += 1.0

    elif normalized_disease == "Psoriasis":
        if answers.get("family_history") == "Yes":
            scores["Genetics"] += 2.0

    elif normalized_disease == "Viral infection":
        if answers.get("spread") == "Yes":
            scores["Direct contact"] += 2.0

    if not scores:
        return "Unknown"

    return max(
        scores,
        key=scores.get,
    )