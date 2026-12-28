from fastapi import APIRouter

router = APIRouter(tags=["Durum"])


@router.get("/health")
def health() -> dict[str, str]:
    """Servis ayakta mı?"""
    return {"status": "ok"}
