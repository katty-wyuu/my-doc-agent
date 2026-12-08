import { create } from "zustand";
interface WorkspaceState {
  query: string;
  aiOpen: boolean;
  setQuery: (query: string) => void;
  toggleAI: () => void;
}
export const useWorkspace = create<WorkspaceState>((set) => ({
  query: "",
  aiOpen: true,
  setQuery: (query) => set({ query }),
  toggleAI: () => set((s) => ({ aiOpen: !s.aiOpen })),
}));
