import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";
import { Type } from "@sinclair/typebox";

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: "ask_user",
    label: "Ask User",
    description:
      "Ask the user a clarifying question before proceeding. Provide `options` whenever discrete choices apply; omit `options` for open-ended text input.",
    parameters: Type.Object({
      question: Type.String({
        description: "The question to display to the user.",
      }),
      options: Type.Optional(
        Type.Array(Type.String(), {
          description:
            "Optional list of choices. When provided, renders as a selectable option card.",
        })
      ),
      placeholder: Type.Optional(
        Type.String({
          description: "Optional placeholder text when asking for free-text input.",
        })
      ),
    }),

    async execute(_toolCallId, params, _signal, _onUpdate, ctx) {
      if (!ctx.hasUI) {
        return {
          content: [
            {
              type: "text",
              text: "No interactive UI available in this session. Ask the user directly in your response.",
            },
          ],
          details: { cancelled: true },
        };
      }

      const choices = params.options?.filter((o) => o.trim().length > 0) ?? [];

      pi.events.emit("herdr:blocked", { active: true, label: params.question });
      try {
        if (choices.length > 0) {
          const selected = await ctx.ui.select(params.question, choices);
          if (selected === undefined) {
            return {
              content: [{ type: "text", text: "User dismissed the prompt." }],
              details: { cancelled: true },
            };
          }
          return {
            content: [{ type: "text", text: `User selected: ${selected}` }],
            details: { answer: selected },
          };
        }

        const answer = await ctx.ui.input(params.question, params.placeholder);
        if (answer === undefined) {
          return {
            content: [{ type: "text", text: "User dismissed the prompt." }],
            details: { cancelled: true },
          };
        }

        return {
          content: [{ type: "text", text: `User answered: ${answer}` }],
          details: { answer },
        };
      } finally {
        pi.events.emit("herdr:blocked", { active: false });
      }
    },
  });
}
