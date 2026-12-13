import {
  Boxes,
  Footprints,
  HousePlus,
  Radio,
  RouteOff,
  Truck,
  ClipboardCheck,
  FlaskConical,
  LayoutDashboard,
  MessageSquareText,
  Microscope,
  Shapes,
  Tent,
  type LucideIcon,
} from 'lucide-react'
import type { Role } from '../api/types'

export type NavItem = {
  to: string
  label: string
  icon: LucideIcon
  roles: Role[]
  end?: boolean
}

export const NAV: NavItem[] = [
  {
    to: '/ops',
    label: 'Ringkasan',
    icon: LayoutDashboard,
    roles: ['bpbd', 'desa'],
    end: true,
  },
  {
    to: '/ops/absen',
    label: 'Absen evakuasi',
    icon: ClipboardCheck,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/zona',
    label: 'Zona bahaya',
    icon: Shapes,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/jalan',
    label: 'Jalan putus',
    icon: RouteOff,
    roles: ['bpbd', 'desa'],
  },
  { to: '/ops/posko', label: 'Posko', icon: Tent, roles: ['bpbd', 'posko'] },
  {
    to: '/ops/kentongan',
    label: 'Kentongan',
    icon: Radio,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/jemput',
    label: 'Jemput prioritas',
    icon: Truck,
    roles: ['bpbd', 'desa'],
  },
  { to: '/ops/logistik', label: 'Logistik', icon: Boxes, roles: ['bpbd'] },
  {
    to: '/ops/sains',
    label: 'Sains & estimasi',
    icon: Microscope,
    roles: ['bpbd', 'desa', 'pengamat'],
  },
  {
    to: '/ops/kanal',
    label: 'Kanal SMS/WA',
    icon: MessageSquareText,
    roles: ['bpbd', 'desa'],
  },
  {
    to: '/ops/kerusakan',
    label: 'Kerusakan',
    icon: HousePlus,
    roles: ['bpbd', 'desa', 'posko'],
  },
  { to: '/ops/gladi', label: 'Gladi digital', icon: Footprints, roles: ['bpbd'] },
  {
    to: '/ops/simulasi',
    label: 'Mode simulasi',
    icon: FlaskConical,
    roles: [],
  },
]
