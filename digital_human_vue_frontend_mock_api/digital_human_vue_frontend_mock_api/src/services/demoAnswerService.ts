import { defaultAnswer, demoQuestions } from '../data/demoQuestions'

export function getDemoAnswer(question: string): string {
  const normalized = question.trim().replace(/[？?。.!！\s]/g, '')
  if (!normalized) return '请输入一个想了解的问题。'

  const exact = demoQuestions.find((item) => item.text.replace(/[？?。.!！\s]/g, '') === normalized)
  if (exact) return exact.answer

  const keywordMap: Array<[string[], string]> = demoQuestions.map((item) => {
    const keywords = item.text
      .replace(/[？?。.!！]/g, '')
      .split(/的|和|与|如何|什么|哪些|？|\s+/)
      .filter((word) => word.length >= 2)
    return [keywords, item.answer]
  })

  for (const [keywords, answer] of keywordMap) {
    if (keywords.some((keyword) => normalized.includes(keyword))) return answer
  }

  if (normalized.includes('人工智能') || normalized.includes('AI')) {
    return '人工智能是一类让计算机系统模拟人类部分智能能力的技术，包括理解语言、识别图像、学习规律和辅助决策。它的价值不在于替代所有人，而是帮助人处理重复、复杂或高频的信息任务。'
  }

  return defaultAnswer
}
