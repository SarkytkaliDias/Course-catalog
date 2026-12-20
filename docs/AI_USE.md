# AI assistance disclosure

An OpenAI coding assistant generated and integrated substantial parts of this implementation. It read the supplied technical specification and Lab 9 source, adapted the existing models, migrations, authentication and GraphQL code, and wrote the learning, real-time and AI services, web application, diagrams, infrastructure, QA scripts and documentation. It generated the geometric covers programmatically and built the short instructional MP4 using a canvas renderer and FFmpeg.

The assistant ran local builds, REST and GraphQL exercises, WebSocket checks and Chrome flows. The first integration run found a committed GraphQL enrollment followed by a cache invalidation error. The fix clears the request-local loader cache safely. See TEST_REPORT.md for runtime differences and unverified environments. Human review, PRs, signatures and team ownership have not been inferred.

The runtime assistant is independent of this development process. In mock mode it uses local vectors and templates. In live mode the official SDK receives the student's submitted text and public course fields. No account, password, enrollment record, session cookie or video file is added to the prompt. The interface warns against sharing personal data with the live service. Instructions live in api/prompts/advisor.md. Inputs and generated text are untrusted. Results are validated and displayed as plain text.

Before submission, review the code, run the documented checks and record actual contributions. Each person should be able to trace a request from the page to the transaction and explain an error path without assistance.

## Tutor extension

The coding assistant continued from the delivered Lab 9 monorepo. It drafted the additional track descriptions, thirty micro-lessons, exercises, server adapters, schema revision, React interface, tests and documentation. The ten new covers came from one AI-generated contact sheet of original editorial illustrations, divided into local WebP files. qa/make-tracks.cjs renders the instructional videos from these covers and the authored text in api/seed/tracks.json using Canvas and FFmpeg. The existing sample remains unchanged. No external video was downloaded or republished. Supplemental URLs are references and require editorial review before use in a public class.

The Tutor prompt lives in api/prompts/tutor.md. Mock examples demonstrate the application flow and are limited in subject coverage. The catalog tools retain their own original integration. Tests used mock, no-key failures and simulated provider transports. No paid service, real OpenRouter key, live OpenAI request or hosted model evaluation was used. Language quality and factual accuracy from live models remain unverified. A student should review generated code and cite the original teaching materials.

Protocol references are [OpenRouter Free](https://openrouter.ai/openrouter/free), [streaming](https://openrouter.ai/docs/api/reference/streaming), [Ollama chat](https://docs.ollama.com/api/chat) and the [official OpenAI Python SDK](https://github.com/openai/openai-python).

## Profile, certificates and original catalog images

The coding assistant extended the existing project with profile validation, SQL aggregates, a password-version check, server-side image conversion, the award transaction, PDF layout, verification UI and additional tests. The logo and seal are vector drawing commands. Inter is embedded under the [SIL Open Font License](../api/fonts/OFL.txt). The QR is encoded locally by ReportLab. Certificate data, profile input and uploaded photos do not go to an AI service.

ImageGen produced two original sets of six photorealistic course scenes and one set of six animal avatars. Sharp separated the images and encoded local WebP assets. The home banner and the ten existing creative course covers were retained. No third-party course images or videos were downloaded in this update. Screenshot and PDF examples use temporary QA identities. Development tests stayed in mock mode.

## Final repository preparation

ChatGPT assisted with README, team roster, local submission checklist and import of the latest project snapshot into a reviewable branch. This is AI-assisted repository preparation, not evidence of independent student work. Runtime code and media are preserved. Human review and real PR records remain required. No runtime test is claimed merely from the import.
