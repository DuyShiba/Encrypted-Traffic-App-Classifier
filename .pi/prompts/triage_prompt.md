# DeepSeek Triage Prompt

Analyze the encrypted traffic application mix with DeepSeek. Flag unusual combinations such as:

- file transfer dominating the host profile
- VPN-heavy traffic that may hide real applications
- streaming and VoIP mixes that are unexpected for the environment
- very low flow counts that make the result unreliable

Return JSON with:

- `triage_mode`
- `severity`
- `summary`
- `flags`

