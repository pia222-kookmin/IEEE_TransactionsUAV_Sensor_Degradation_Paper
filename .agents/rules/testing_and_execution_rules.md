# Agent Execution & Testing Rules

1. **Agent Implementation Only**:
   - The agent is responsible for design, architecture planning, code implementation, refactoring, and documentation.
   - The agent does NOT run token-heavy, long-running LLM tests, or background benchmark tasks directly.

2. **User-Driven Testing & Execution**:
   - For all tests (pytest, CLI end-to-end verification, pipeline execution), the agent MUST provide the exact terminal commands for the user to execute directly.
   - The agent describes the expected output and verification criteria clearly.

3. **Feedback & Iterative Debugging**:
   - The user executes the test commands in their terminal and provides feedback or error traces if any issues arise.
   - The agent analyzes the user's feedback/errors and applies the necessary fixes immediately.

4. **Documentation Rule on Verification**:
   - Once implementation is completed and user verification/testing passes, the walkthrough and verification details must be appended to the bottom of the original numbered implementation plan / architecture markdown file (e.g. `docs/PHASE_X_..._ARCHITECTURE.md`).
