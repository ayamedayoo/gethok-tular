import { IconSquareNumber1, IconSquareNumber2, IconSquareNumber3, IconSquareNumber4 } from '@tabler/icons-react'

const icons = { 1: IconSquareNumber1, 2: IconSquareNumber2, 3: IconSquareNumber3, 4: IconSquareNumber4 }

export function NumberIcon({ value, className = 'size-6' }: { value: keyof typeof icons; className?: string }) {
  const Icon = icons[value]
  return <Icon className={className} stroke={1.65} aria-hidden="true" />
}
