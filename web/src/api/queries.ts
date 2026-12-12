import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, api, read, send, type Scene, type ScheduleInput, type StripState } from "./client";

export const queryKeys = {
  session: ["session"],
  state: ["state"],
  effects: ["effects"],
  palettes: ["palettes"],
  presets: ["presets"],
  schedules: ["schedules"],
} as const;

/** How often to re-read the strip's state, so changes from schedules and other phones show up. */
const STATE_REFRESH_MILLISECONDS = 5000;

/** Whether this browser holds a session cookie the server accepts. */
export function useSession() {
  return useQuery({
    queryKey: queryKeys.session,
    queryFn: async () => {
      const { response } = await api.GET("/api/session");
      if (response.status === 401) {
        return false;
      }
      if (!response.ok) {
        throw new ApiError(response.status, "The server couldn't check whether you're signed in.");
      }
      return true;
    },
  });
}

export function useSignIn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (token: string) => send(api.POST("/api/session", { body: { token } })),
    onSuccess: async () => {
      queryClient.setQueryData(queryKeys.session, true);
      await queryClient.invalidateQueries();
    },
  });
}

export function useSignOut() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => send(api.DELETE("/api/session")),
    onSuccess: () => {
      queryClient.setQueryData(queryKeys.session, false);
    },
  });
}

export function useStripState() {
  return useQuery({
    queryKey: queryKeys.state,
    queryFn: () => read(api.GET("/api/state")),
    refetchInterval: STATE_REFRESH_MILLISECONDS,
  });
}

/** The effects, palettes and presets only change when the server is updated, so they're read once. */
export function useEffects() {
  return useQuery({
    queryKey: queryKeys.effects,
    queryFn: () => read(api.GET("/api/effects")),
    staleTime: Infinity,
  });
}

export function usePalettes() {
  return useQuery({
    queryKey: queryKeys.palettes,
    queryFn: () => read(api.GET("/api/palettes")),
    staleTime: Infinity,
  });
}

export function usePresets() {
  return useQuery({
    queryKey: queryKeys.presets,
    queryFn: () => read(api.GET("/api/presets")),
    staleTime: Infinity,
  });
}

export function useSchedules() {
  return useQuery({
    queryKey: queryKeys.schedules,
    queryFn: () => read(api.GET("/api/schedules")),
  });
}

/** The strip routes answer with the strip's new state, which replaces the cached copy. */
function useStripMutation<Change>(change: (value: Change) => Promise<StripState>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: change,
    onSuccess: (state) => {
      queryClient.setQueryData(queryKeys.state, state);
    },
  });
}

export function useShowScene() {
  return useStripMutation((scene: Scene) => read(api.PUT("/api/scene", { body: scene })));
}

export function useSetPower() {
  return useStripMutation((power: boolean) => read(api.PUT("/api/power", { body: { power } })));
}

export function useSetBrightness() {
  return useStripMutation((brightness: number) => read(api.PUT("/api/brightness", { body: { brightness } })));
}

/** Creates a schedule, or replaces the one with `id` when editing. */
export function useSaveSchedule() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, schedule }: { id: string | null; schedule: ScheduleInput }) => {
      if (id === null) {
        return read(api.POST("/api/schedules", { body: schedule }));
      }
      return read(
        api.PUT("/api/schedules/{schedule_id}", {
          params: { path: { schedule_id: id } },
          body: schedule,
        }),
      );
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: queryKeys.schedules }),
  });
}

export function useDeleteSchedule() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      send(api.DELETE("/api/schedules/{schedule_id}", { params: { path: { schedule_id: id } } })),
    onSettled: () => queryClient.invalidateQueries({ queryKey: queryKeys.schedules }),
  });
}
