// ARASH CREW — a sequential multi-agent workflow using the configured text provider.
import { runTextProvider } from "./router.js";
const MAX_PROMPT = 4000;
export function buildCrewTasks(prompt) {
  const input = String(prompt || "").trim();
  if (!input) throw new TypeError("درخواست گروه هوشمند خالی است.");
  if (input.length > MAX_PROMPT) throw new RangeError("درخواست گروه هوشمند حداکثر ۴۰۰۰ نویسه باشد.");
  return [
    { role: "analyst", system: "You are ARASH CREW Analyst. Break the request into facts, goals, constraints, and unknowns. Do not invent facts. Reply in the user's language." },
    { role: "reviewer", system: "You are ARASH CREW Reviewer. Critically inspect the analyst's work, identify errors, missing evidence, risks, and uncertainty. Do not add unsupported facts. Reply in the user's language." },
    { role: "synthesizer", system: "You are ARASH CREW Lead. Produce one useful final answer using the request, analyst notes, and reviewer critique. Clearly distinguish facts, assumptions, and unknowns. Reply in the user's language." }
  ].map(task => ({ ...task, input }));
}
export async function runCrew(prompt, env) {
  const tasks = buildCrewTasks(prompt), outputs = [];
  let context = tasks[0].input;
  for (const task of tasks) {
    const result = await runTextProvider("chat", [
      { role: "system", content: task.system },
      { role: "user", content: task.role === "analyst" ? task.input : "Original request:\n" + task.input + "\n\nPrevious work:\n" + context }
    ], env);
    const output = String(result.text || "").trim();
    if (!output) throw new Error("یکی از عامل‌های ARASH CREW پاسخ خالی برگرداند.");
    outputs.push({ agent: task.role, provider: result.provider, model: result.model, output });
    context += "\n\n" + task.role.toUpperCase() + ":\n" + output;
  }
  return { engine: "ARASH CREW", version: "0.1.0", status: "completed", orchestration: "sequential-three-role", agents: outputs, final: outputs[outputs.length - 1].output };
}
