import type { UserSettingsUpdate } from '@meridian/shared/types'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { getDiagnostics, getHealth, getSettings, updateSettings } from './api'

export const queryKeys = {
  health: ['system', 'health'] as const,
  diagnostics: ['system', 'diagnostics'] as const,
  settings: ['setup', 'settings'] as const,
}

export function useHealthQuery() {
  return useQuery({ queryKey: queryKeys.health, queryFn: getHealth })
}

export function useDiagnosticsQuery(enabled: boolean) {
  return useQuery({ queryKey: queryKeys.diagnostics, queryFn: getDiagnostics, enabled })
}

export function useSettingsQuery() {
  return useQuery({ queryKey: queryKeys.settings, queryFn: getSettings })
}

export function useUpdateSettingsMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UserSettingsUpdate) => updateSettings(payload),
    onSuccess: (data) => {
      queryClient.setQueryData(queryKeys.settings, data)
      void queryClient.invalidateQueries({ queryKey: queryKeys.health })
    },
  })
}
