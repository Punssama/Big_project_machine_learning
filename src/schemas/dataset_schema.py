from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, ValidationError, model_validator

# Khóa cứng 4 nhãn phân loại cho pha Pre-CI
RootCauseCategory = Literal[
    "CLEAN_PASS",
    "SYNTAX_FORMAT_CONFLICT",
    "DEPENDENCY_CONFIG_CONFLICT",
    "LOGIC_SEMANTIC_CONFLICT",
]

# Khóa cứng 4 hành động điều phối đầu ra
TriageRoute = Literal[
    "AUTO_MERGE_CI",
    "AUTO_RESOLVE_BOT",
    "AI_CONFIG_AGENT",
    "SENIOR_DEV_REVIEW",
]


class PRMetadata(BaseModel):
    """Thông tin định danh Pull Request (chỉ dùng để chia tập train/test, không đưa vào model)."""
    repo_name: str
    pr_number: int = Field(ge=1)
    base_branch: str = "main"
    head_branch: str
    common_ancestor_sha: str = Field(min_length=7, max_length=40)
    primary_language: str
    created_at: datetime


class GitMetrics(BaseModel):
    """Đặc trưng dạng bảng (Tabular) — đầu vào sở trường của Random Forest & LightGBM."""
    overlapping_files_count: int = Field(ge=0)
    total_files_changed_base: int = Field(ge=0)
    total_files_changed_head: int = Field(ge=0)
    code_churn_lines: int = Field(ge=0)
    conflict_hunks_count: int = Field(ge=0)
    branch_lifetime_hours: float = Field(ge=0.0)
    commits_count_base: int = Field(ge=0)
    commits_count_head: int = Field(ge=1)
    unique_authors_count: int = Field(ge=1)
    is_config_or_build_file_touched: bool = False


class TextArtifacts(BaseModel):
    """Đặc trưng văn bản/mã nguồn — đầu vào sở trường của TF-IDF + PCA + SVM."""
    file_extensions: list[str] = Field(default_factory=list)
    commit_messages: str = ""
    conflict_diff_raw: str = ""
    conflict_diff_cleaned: str = ""


class ConflictLabels(BaseModel):
    """Biến mục tiêu (Y) và quyết định điều phối."""
    has_textual_conflict: bool
    root_cause_category: RootCauseCategory
    triage_route: TriageRoute


class ResolutionReference(BaseModel):
    """Dữ liệu lịch sử cách sửa (chỉ có trên tập train để phục vụ truy xuất ca tương tự)."""
    resolution_strategy: Literal["AUTO_MERGED", "BOT_RESOLVED", "MANUAL_MERGE"]
    resolved_diff: str = ""
    resolution_time_minutes: Optional[float] = Field(default=None, ge=0.0)


class ConflictSample(BaseModel):
    """Cấu trúc 1 dòng dữ liệu chuẩn trong file .jsonl."""
    sample_id: str
    metadata: PRMetadata
    git_metrics: GitMetrics
    text_artifacts: TextArtifacts
    labels: ConflictLabels
    resolution_reference: Optional[ResolutionReference] = None

    @model_validator(mode="after")
    def validate_domain_consistency(self) -> "ConflictSample":
        """Kiểm tra tính nhất quán nghiệp vụ giữa các trường dữ liệu."""
        # Quy tắc 1: Nếu là CLEAN_PASS thì không thể có conflict_hunks > 0
        if self.labels.root_cause_category == "CLEAN_PASS" and self.git_metrics.conflict_hunks_count > 0:
            raise ValueError("Mẫu CLEAN_PASS không được phép có conflict_hunks_count > 0.")

        # Quy tắc 2: Nếu Git đã đánh dấu has_textual_conflict=True thì số hunk xung đột phải >= 1
        if self.labels.has_textual_conflict and self.git_metrics.conflict_hunks_count == 0:
            raise ValueError("has_textual_conflict=True nhưng conflict_hunks_count đang bằng 0.")

        return self


# --- ĐOẠN CODE TỰ KIỂM CHỨNG SCHEMA ---
if __name__ == "__main__":
    # 1. Thử tạo một mẫu dữ liệu hợp lệ
    valid_sample = ConflictSample(
        sample_id="gh_demo_pr101_a1b2c3d",
        metadata=PRMetadata(
            repo_name="org/payment-service",
            pr_number=101,
            head_branch="feature/retry",
            common_ancestor_sha="a1b2c3d4e5",
            primary_language="Java",
            created_at="2026-11-20T10:00:00Z",
        ),
        git_metrics=GitMetrics(
            overlapping_files_count=1,
            total_files_changed_base=3,
            total_files_changed_head=4,
            code_churn_lines=45,
            conflict_hunks_count=1,
            branch_lifetime_hours=18.5,
            commits_count_base=2,
            commits_count_head=5,
            unique_authors_count=2,
            is_config_or_build_file_touched=False,
        ),
        text_artifacts=TextArtifacts(
            file_extensions=[".java"],
            commit_messages="feat: update retry threshold",
            conflict_diff_raw="<<<<<<< HEAD\nint retry = 3;\n=======\nint retry = 5;\n>>>>>>> feature/retry",
            conflict_diff_cleaned="int retry = <NUM>; <SEP> int retry = <NUM>;",
        ),
        labels=ConflictLabels(
            has_textual_conflict=True,
            root_cause_category="LOGIC_SEMANTIC_CONFLICT",
            triage_route="SENIOR_DEV_REVIEW",
        ),
    )
    print("[OK] Đã xác thực mẫu hợp lệ:", valid_sample.sample_id)

    # 2. Thử cố tình truyền dữ liệu mâu thuẫn để xem Pydantic chặn lại thế nào
    try:
        broken_data = valid_sample.model_dump()
        broken_data["labels"]["root_cause_category"] = "CLEAN_PASS"  # Mâu thuẫn với conflict_hunks_count=1
        ConflictSample(**broken_data)
    except ValidationError as e:
        print("[BLOCKED] Pydantic đã chặn thành công dữ liệu mâu thuẫn:\n", e.errors()[0]["msg"])