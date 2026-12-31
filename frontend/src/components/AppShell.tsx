'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { BarChart3, Download, Search, Users, History, Database, LogOut } from 'lucide-react'
import { useAuthStore } from '@/store/authStore'

const nav = [
	{ href: '/dashboard', label: 'Dashboard', icon: BarChart3 },
	{ href: '/discover', label: 'Discover', icon: Search },
	{ href: '/searches', label: 'Research', icon: History },
	{ href: '/leads', label: 'Leads', icon: Users },
	{ href: '/exports', label: 'Exports', icon: Download },
]

export default function AppShell({ children }: { children: React.ReactNode }) {
	const pathname = usePathname()
	const clearAuth = useAuthStore((state) => state.clearAuth)
	const user = useAuthStore((state) => state.user)

	function logout() {
		clearAuth()
		if (typeof window !== 'undefined') {
			localStorage.removeItem('access_token')
			window.location.href = '/login'
		}
	}

	return (
		<div className="min-h-screen lg:grid lg:grid-cols-[240px_1fr]">
			<aside className="hidden lg:flex border-r border-border bg-card/60 flex-col p-5">
				<Link href="/dashboard" className="flex items-center gap-3 px-2 mb-8">
					<div className="h-9 w-9 rounded-xl bg-primary flex items-center justify-center font-bold">G</div>
					<div>
						<div className="font-semibold">GRIOT</div>
						<div className="text-xs text-muted-foreground">Intelligence</div>
					</div>
				</Link>
				<nav className="space-y-1">
					{nav.map((item) => {
						const Icon = item.icon
						const active = pathname === item.href
						return (
							<Link
								key={item.href}
								href={item.href}
								className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition ${
									active
										? 'bg-primary text-primary-foreground'
										: 'text-muted-foreground hover:bg-secondary hover:text-foreground'
								}`}
							>
								<Icon size={18} />
								{item.label}
							</Link>
						)
					})}
				</nav>
				<button
					onClick={logout}
					className="mt-auto flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-muted-foreground hover:bg-secondary hover:text-foreground"
				>
					<LogOut size={18} />
					Sign out
				</button>
			</aside>
			<div className="min-w-0">
				<header className="h-16 border-b border-border bg-card/40 px-5 lg:px-8 flex items-center justify-between">
					<div className="flex items-center gap-2 text-sm text-muted-foreground">
						<Database size={16} />
						Griot workspace
					</div>
					{user && (
						<div className="h-9 w-9 rounded-full bg-secondary flex items-center justify-center text-sm font-semibold">
							{user.username.slice(0, 2).toUpperCase()}
						</div>
					)}
				</header>
				<main className="p-5 lg:p-8">{children}</main>
			</div>
		</div>
	)
}
