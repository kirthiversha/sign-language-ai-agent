class Orchestrator:
    """Lightweight planning agent (adds PLAN step)"""

    def __init__(self, ai_assistant, user_manager):
        self.ai = ai_assistant
        self.user_manager = user_manager

        # simple task map (extensible)
        self.locations = {
            'LIBRARY': "Building B, 2nd Floor 📚",
            'CANTEEN': "Building A, Ground Floor 🍽️",
            'CLASSROOM': "Buildings C & D 🏫"
        }

    def handle(self, sign, user):
        print(f"🧠 [PLAN] Received sign: {sign}")

        # --- THINK already done by vision ---
        intent = self._infer_intent(sign, user)

        # --- PLAN ---
        plan = self._make_plan(intent, sign, user)

        # --- EXECUTE ---
        response = self._execute(plan, sign, user)

        return response

    def _infer_intent(self, sign, user):
        # tiny reasoning step (can be upgraded later)
        if sign in self.locations:
            return "NAVIGATE"
        if sign == "HELP":
            return "ASSIST"
        return "GENERAL"

    def _make_plan(self, intent, sign, user):
        print(f"🧠 [PLAN] Intent: {intent}")

        if intent == "NAVIGATE":
            return {
                "type": "NAVIGATION",
                "target": sign,
                "steps": ["locate_place", "describe_route"]
            }

        if intent == "ASSIST":
            return {
                "type": "ASSIST",
                "steps": ["suggest_options"]
            }

        return {
            "type": "CONVERSE",
            "steps": ["generate_response"]
        }

    def _execute(self, plan, sign, user):
        print(f"⚙️ [EXECUTE] Plan: {plan['type']}")

        if plan["type"] == "NAVIGATION":
            loc = self.locations.get(plan["target"], "Unknown location")
            return f"{plan['target']} is at {loc}"

        if plan["type"] == "ASSIST":
            return f"Hi {user}! I can guide you to Library, Canteen, or Classroom."

        # fallback to your AI (LLM)
        return self.ai.process_sign(sign, user)