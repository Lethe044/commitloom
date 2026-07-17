"""
commitloom — Python API example.

Shows how to use commitloom programmatically
without the interactive CLI.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from commitloom import CommitGenerator, CommitConfig
from commitloom.git import DiffSummary
from commitloom.models import CommitType


def demo_with_sample_diff():
    """
    Demonstrate commitloom using a hardcoded sample diff.
    No git repo or staged changes required.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Set ANTHROPIC_API_KEY to run this example.")
        sys.exit(1)

    # Simulate a diff — in real usage this comes from git.get_staged_diff()
    sample_diff = DiffSummary(
        raw="""diff --git a/auth/middleware.py b/auth/middleware.py
index a1b2c3d..e4f5g6h 100644
--- a/auth/middleware.py
+++ b/auth/middleware.py
@@ -10,6 +10,20 @@ class AuthMiddleware:
     def __init__(self, app):
         self.app = app

+    def verify_token(self, token: str) -> bool:
+        \"\"\"Verify JWT token signature and expiry.\"\"\"
+        try:
+            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
+            return payload.get("exp", 0) > time.time()
+        except jwt.ExpiredSignatureError:
+            return False
+        except jwt.InvalidTokenError:
+            return False
+
+    def get_user_id(self, token: str) -> Optional[str]:
+        \"\"\"Extract user ID from a valid JWT token.\"\"\"
+        payload = jwt.decode(token, self.secret, algorithms=["HS256"])
+        return payload.get("user_id")
+
     def __call__(self, environ, start_response):
         token = environ.get("HTTP_AUTHORIZATION", "").replace("Bearer ", "")
""",
        files_changed=["auth/middleware.py"],
        added_lines=14,
        removed_lines=0,
        branch="feature/jwt-auth",
        repo_root="/tmp/demo",
    )

    config = CommitConfig(
        alternatives=2,
        scope="auth",
    )

    print("\ncommitloom Python API demo")
    print("=" * 40)
    print(f"Files  : {sample_diff.files_changed}")
    print(f"Branch : {sample_diff.branch}")
    print(f"Lines  : +{sample_diff.added_lines}")
    print()

    gen = CommitGenerator(api_key=api_key)
    messages = gen.generate(sample_diff, config, verbose=True)

    print("\nGenerated messages:")
    for i, msg in enumerate(messages):
        label = "→ [recommended]" if i == 0 else f"  [option {i + 1}]"
        print(f"\n{label}")
        print(f"  Short : {msg.short()}")
        if msg.body:
            print(f"  Body  : {msg.body}")
        if msg.alternatives:
            print(f"  Other : {', '.join(msg.alternatives)}")


if __name__ == "__main__":
    demo_with_sample_diff()
