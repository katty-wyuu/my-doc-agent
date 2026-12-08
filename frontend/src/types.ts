import type { JSONContent } from "@tiptap/react";

export interface User {
  id: string;
  name: string;
  email: string;
}
export interface Summary {
  id: string;
  title: string;
  version: number;
  plain_text: string;
  created_at: string;
  updated_at: string;
}
export interface Document extends Summary {
  content: JSONContent;
  schema_version: number;
}
export interface Draft {
  title: string;
  content: JSONContent;
}
export interface Preview {
  operation: string;
  document_id: string;
  version: number;
  content: JSONContent;
  text: string;
}
