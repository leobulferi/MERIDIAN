import { QueryClient } from '@tanstack/react-query'

// Low Resource Mode default (CLAUDE.md §3): no aggressive polling, limited retries.
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})
