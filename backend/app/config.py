from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{BASE_DIR / 'healthnav.db'}"
    use_llm: bool = True
    llm_model: str = "claude-opus-5-5"
    # Free providers. Keys go in backend/.env (never commit it). Check model IDs in each console.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-flash-lite-latest"
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"
    openrouter_api_key: str | None = None
    openrouter_model: str = "openrouter/free"
    nvidia_api_key: str | None = None  # build.nvidia.com, free trial (prototyping use only)
    nvidia_model: str = "qwen/qwen4-35b-a3b"
    nvidia_vision_model: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"  # backup reader for photos
    anthropic_api_key: str | None = None  # optional, paid
    llm_extractors: str = "gemini,groq"  # these run in parallel and vote
    llm_judge: str = "openrouter,nvidia,groq,gemini"  # first configured one not already extracting breaks ties
    llm_timeout: float = 10.0
    scan_timeout: float = 45.0  # reading a photo or PDF takes longer than a text call
    cors_origins: str = "http://localhost:3000,https://localhost,capacitor://localhost,http://localhost"
    model_dir: Path = BASE_DIR / "artifacts"
    admin_passcode: str = ""  # at least 12 characters; admin endpoints stay closed until this is set

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

BRAND = "Sehat Saathi"  # working name; change here (and in frontend src/lib/brand.ts) to rename

DISCLAIMER_EN = (
    "This is general guidance, not a medical diagnosis. Please consult a qualified doctor. "
    "In an emergency, call 108 or 112."
)
DISCLAIMER_HI = (
    "यह सामान्य जानकारी है, चिकित्सीय निदान नहीं। कृपया योग्य डॉक्टर से परामर्श करें। "
    "आपातकाल में 108 या 112 पर कॉल करें।"
)
COST_LABEL = (
    "Indicative estimate from our cost model. Facilities are real (OpenStreetMap); their package prices "
    "are modelled on public rate lists (PM-JAY / CGHS), not published by the hospitals. Actual bills vary."
)
COST_LABEL_HI = (
    "हमारे कॉस्ट मॉडल का अनुमान। अस्पताल असली हैं (OpenStreetMap); पैकेज के दाम सरकारी रेट लिस्ट (PM-JAY / CGHS) "
    "पर आधारित हैं, अस्पतालों ने ये प्रकाशित नहीं किए हैं। असली बिल अलग हो सकता है।"
)
