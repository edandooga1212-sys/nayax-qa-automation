import {
  LayoutDashboard,
  Smartphone,
  BrainCircuit,
  ClipboardList,
  Plus
} from 'lucide-react';
import { motion } from 'motion/react';

interface SidebarProps {
  activePage: string;
  onNavigate: (page: string) => void;
}

export default function Sidebar({ activePage, onNavigate }: SidebarProps) {
  const navItems = [
    { icon: LayoutDashboard, label: 'Dashboard', id: 'dashboard' },
    { icon: BrainCircuit,    label: 'Agents',    id: 'agents'    },
    { icon: ClipboardList,   label: 'Tests',     id: 'tests'     },
  ];

  return (
    <aside className="h-screen w-64 fixed left-0 top-0 border-r border-outline-variant/15 bg-background flex flex-col pt-20 pb-8 px-4 z-40 font-headline font-semibold">
      <div className="mb-10 px-4">
        <h1 className="text-primary-container uppercase tracking-widest text-xl">NAYAX QA</h1>
        <p className="text-white/40 text-[10px] uppercase tracking-tighter">Automation Framework</p>
      </div>

      <nav className="flex-grow space-y-2">
        {navItems.map((item) => (
          <motion.button
            key={item.label}
            onClick={() => onNavigate(item.id)}
            whileHover={{ x: 4 }}
            className={`w-full flex items-center gap-3 px-4 py-3 transition-all ease-in-out duration-300 text-left ${
              activePage === item.id
                ? 'text-primary-container border-r-2 border-primary-container bg-gradient-to-r from-primary-container/10 to-transparent'
                : 'text-white/40 hover:bg-white/5 hover:text-white'
            }`}
          >
            <item.icon size={20} />
            <span>{item.label}</span>
          </motion.button>
        ))}
      </nav>

      <div className="mt-auto space-y-6">
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          className="w-full py-3 bg-primary-container text-on-primary-container rounded-xl font-bold text-sm tracking-tight hover:shadow-[0_0_20px_rgba(255,215,0,0.1)] transition-all flex items-center justify-center gap-2"
        >
          <Plus size={18} />
          Run All Tests
        </motion.button>

        <div className="px-4 border-t border-outline-variant/15 pt-6">
          <div className="flex items-center gap-3 text-white/40 text-sm">
            <Smartphone size={18} />
            <div>
              <div className="text-white/60 text-xs font-bold">af8e6020</div>
              <div className="text-[10px]">Android 10 • Connected</div>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
