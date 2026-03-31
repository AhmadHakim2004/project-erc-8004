import { query } from "@anthropic-ai/claude-agent-sdk";

for await (const message of query({
  prompt: "you are a helpful agent fronting a mcp server",
  options: { allowedTools: ["Read", "Edit", "Bash"] }
})) {
  console.log(message); // Claude reads the file, finds the bug, edits it
}
