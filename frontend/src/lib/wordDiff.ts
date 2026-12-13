export type DiffPart = { text: string; kind: 'same' | 'added' | 'removed' }

/**
 * Selisih per kata (LCS) antara pesan tercatat dan pesan yang diperiksa.
 * Spasi ikut sebagai token supaya teks bisa disusun ulang persis.
 */
export function wordDiff(expected: string, received: string): DiffPart[] {
  const a = expected.split(/(\s+)/).filter(Boolean)
  const b = received.split(/(\s+)/).filter(Boolean)
  // Pesan MAGMA pendek (< 5000 karakter), matriks LCS masih ringan.
  const dp = Array.from({ length: a.length + 1 }, () => new Uint16Array(b.length + 1))
  for (let i = a.length - 1; i >= 0; i--)
    for (let j = b.length - 1; j >= 0; j--)
      dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1])

  const out: DiffPart[] = []
  const push = (text: string, kind: DiffPart['kind']) => {
    const last = out[out.length - 1]
    if (last && last.kind === kind) last.text += text
    else out.push({ text, kind })
  }
  let i = 0
  let j = 0
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) {
      push(a[i], 'same')
      i++
      j++
    } else if (dp[i + 1][j] >= dp[i][j + 1]) push(a[i++], 'removed')
    else push(b[j++], 'added')
  }
  while (i < a.length) push(a[i++], 'removed')
  while (j < b.length) push(b[j++], 'added')
  return out
}
