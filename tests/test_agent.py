import json
import unittest

from assistant.agent import MAX_STEPS, run_agent

TOOLS = [
    {"name": "list_invoices", "description": "", "schema": {"type": "object"}, "read_only": True},
    {"name": "classify_invoice", "description": "", "schema": {"type": "object"}, "read_only": False},
]


def call(name, args=None):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"id": "1", "type": "function", "function": {"name": name, "arguments": json.dumps(args or {})}}]}


def say(text):
    return {"role": "assistant", "content": text}


class AgentTest(unittest.IsolatedAsyncioTestCase):
    async def run_with(self, replies, approve=True):
        self.executed, self.asked = [], []
        replies = iter(replies)

        async def call_tool(name, args):
            self.executed.append(name)
            return True, "ok"

        def confirm(name, args):
            self.asked.append(name)
            return approve

        return await run_agent("q", lambda m, t: next(replies), TOOLS, call_tool, confirm)

    async def test_read_tools_run_without_asking(self):
        answer = await self.run_with([call("list_invoices"), say("Two pending.")])
        self.assertEqual((answer, self.executed, self.asked), ("Two pending.", ["list_invoices"], []))

    async def test_write_refused_by_user_never_runs(self):
        answer = await self.run_with(
            [call("classify_invoice"), say("I have classified it."), say("It has been saved.")],
            approve=False)
        self.assertEqual(self.executed, [])
        self.assertTrue(answer.startswith("WARNING"))

    async def test_approved_write_may_be_reported(self):
        answer = await self.run_with([call("classify_invoice"), say("I have classified it.")])
        self.assertEqual(answer, "I have classified it.")

    async def test_made_up_id_is_rejected_before_bothering_the_user(self):
        await self.run_with([call("classify_invoice", {"invoice_id": "pharmacy"}), say("I could not.")])
        self.assertEqual((self.executed, self.asked), ([], []))

    async def test_unknown_tool_is_not_executed(self):
        await self.run_with([call("delete_everything"), say("I could not do that.")])
        self.assertEqual(self.executed, [])

    async def test_stops_at_step_limit_and_still_guards(self):
        answer = await self.run_with([call("list_invoices")] * (MAX_STEPS - 1) + [say("I sent it.")])
        self.assertEqual(len(self.executed), MAX_STEPS - 1)
        self.assertTrue(answer.startswith("WARNING"))


if __name__ == "__main__":
    unittest.main()
