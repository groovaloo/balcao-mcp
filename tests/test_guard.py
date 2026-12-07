import unittest

from assistant.guard import unbacked_claim


class GuardTest(unittest.TestCase):
    def test_flags_claims_without_a_tool(self):
        for text in ("I have classified invoice F-101.", "A fatura foi classificada.",
                     "Email enviado com sucesso.", "O pedido foi enviado no portal.",
                     "The payment has been sent.", "Apaguei a mensagem.",
                     "Vou classificar as duas faturas.", "I will now classify them."):
            self.assertIsNotNone(unbacked_claim(text, set()), text)

    def test_accepts_claim_backed_by_successful_tool(self):
        self.assertIsNone(unbacked_claim("I've saved invoice F-101.", {"classify_invoice"}))

    def test_ignores_negations_and_descriptions(self):
        for text in ("I did not send anything.", "A fatura não foi classificada.",
                     "No invoices have been classified.", "F-101 is classified as health.",
                     "You have two pending invoices.", "Posso classificar a fatura, se quiser."):
            self.assertIsNone(unbacked_claim(text, set()), text)


if __name__ == "__main__":
    unittest.main()
