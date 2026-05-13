export type SceneKey = 'enterprise' | 'ai' | 'space' | 'life'
export type AppStatus =
  | 'idle'
  | 'creating'
  | 'connecting'
  | 'connected'
  | 'listening'
  | 'transcribing'
  | 'thinking'
  | 'speaking'
  | 'interrupted'
  | 'closed'
  | 'failed'

export interface DemoQuestion {
  id: string
  text: string
  answer: string
}

export interface HistoryItem {
  id: string
  turnId?: string
  question: string
  answer: string
  time: string
  expanded: boolean
}
