import { Extension, type JSONContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Image from "@tiptap/extension-image";
import UniqueID from "@tiptap/extension-unique-id";

export const extensions = [
  StarterKit.configure({
    heading: { levels: [1, 2, 3] },
    link: { openOnClick: false, protocols: ["https", "http", "mailto"] },
  }),
  Image.configure({ allowBase64: false }),
  UniqueID.configure({
    types: [
      "paragraph",
      "heading",
      "blockquote",
      "bulletList",
      "orderedList",
      "listItem",
      "codeBlock",
      "horizontalRule",
      "image",
    ],
  }),
  Extension.create({ name: "paperplane" }),
];

export function sharedContent(
  content: JSONContent,
  token: string,
): JSONContent {
  return {
    ...content,
    ...(content.type === "image"
      ? {
          attrs: {
            ...content.attrs,
            src: `${content.attrs?.src}?share=${encodeURIComponent(token)}`,
          },
        }
      : {}),
    ...(content.content
      ? { content: content.content.map((child) => sharedContent(child, token)) }
      : {}),
  };
}
