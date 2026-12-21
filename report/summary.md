RingTrace AI ranks loan applications and groups suspected fraud rings for human review. It connects devices, SIMs and payout accounts, checks identity variations and detects rapid changes on shared phones. Each application score uses only earlier evidence. Analysts can compare what was known then with the ring visible later.

On our 5,000 synthetic applications, the official checker scored 79.7/100. Ring recall was 93.0% and application recall at the checker’s 2% false-positive target was 68.4%. Across eight harder simulations the mean score was 62.94. Shared service desks can trigger unnecessary reviews. We have not tested live lending traffic or independently authored cases.

The detector and dashboard run offline with Python 3.11. ChatGPT and Codex assisted design, implementation, testing and documentation. The demo uses Playwright, FFmpeg and a synthetic macOS voice.
