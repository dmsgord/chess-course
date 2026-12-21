import type { PracticeItem, Uci } from "./schema";

export type MoveResult = "best" | "accepted" | "wrong";

/** Ход игрока номер playerMoveIndex (0 — первый ход игрока в позиции). */
export function checkMove(item: PracticeItem, playerMoveIndex: number, move: Uci): MoveResult {
  if (item.line[2 * playerMoveIndex] === move) return "best";
  if (item.accepted[playerMoveIndex]?.includes(move)) return "accepted";
  return "wrong";
}
