<template>
  <div class="min-h-screen flex bg-slate-50 dark:bg-slate-900">
    <Toast />
    <!-- Dedicated Finance / Treasury Sidebar -->
    <aside
      class="fixed inset-y-0 left-0 z-50 bg-slate-900 text-slate-100 border-r border-slate-800 transform transition-all duration-300 lg:translate-x-0 overflow-y-auto overflow-x-hidden flex flex-col justify-between"
      :class="[
        sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        isCollapsed ? 'w-20' : 'w-64'
      ]"
    >
      <div>
        <!-- Brand Header -->
        <div
          class="h-16 flex items-center border-b border-slate-800 px-4"
          :class="isCollapsed ? 'justify-center' : 'justify-between'"
        >
          <NuxtLink to="/dashboard/keuangan" class="flex items-center gap-3 min-w-0">
            <div class="w-9 h-9 bg-emerald-600 rounded-xl flex items-center justify-center shrink-0 shadow-sm shadow-emerald-600/30">
              <i class="pi pi-wallet text-white text-sm"></i>
            </div>
            <div v-show="!isCollapsed" class="min-w-0">
              <div class="font-bold text-white truncate text-sm leading-tight">Treasury Keuangan</div>
              <div class="text-[10px] text-emerald-400 uppercase tracking-wider">Asy-Syuuraa Batam</div>
            </div>
          </NuxtLink>
          <button
            v-show="!isCollapsed"
            @click="isCollapsed = !isCollapsed"
            class="hidden lg:flex items-center justify-center w-7 h-7 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            title="Kecilkan Sidebar"
          >
            <i class="pi pi-angle-left text-sm"></i>
          </button>
        </div>

        <!-- Finance Navigation -->
        <nav class="space-y-1.5" :class="isCollapsed ? 'p-2' : 'p-3'">
          <NuxtLink
            v-for="item in financeMenus"
            :key="item.to"
            :to="item.to"
            class="flex items-center rounded-xl text-slate-300 hover:bg-slate-800 hover:text-white transition group"
            :class="isCollapsed ? 'justify-center p-3' : 'gap-3 px-3.5 py-2.5'"
            exact-active-class="!bg-emerald-600 !text-white font-semibold shadow-sm"
            :title="item.label"
          >
            <i :class="item.icon" class="text-base shrink-0"></i>
            <span v-show="!isCollapsed" class="text-xs sm:text-sm truncate">{{ item.label }}</span>
          </NuxtLink>
        </nav>
      </div>

      <!-- Bottom Switch Back to Main Portal -->
      <div class="p-3 border-t border-slate-800 space-y-2">
        <NuxtLink
          to="/dashboard"
          class="w-full flex items-center rounded-xl p-2.5 text-slate-300 hover:text-white hover:bg-slate-800 transition border border-slate-700/80"
          :class="isCollapsed ? 'justify-center' : 'justify-start gap-2.5'"
          title="Kembali ke Portal Utama"
        >
          <i class="pi pi-arrow-left text-xs text-emerald-400"></i>
          <span v-show="!isCollapsed" class="text-xs font-medium">Kembali ke Portal Utama</span>
        </NuxtLink>
      </div>
    </aside>

    <!-- Main Content -->
    <div
      class="flex-1 min-h-screen transition-all duration-300 flex flex-col min-w-0"
      :class="isCollapsed ? 'lg:ml-20' : 'lg:ml-64'"
    >
      <header class="h-16 bg-white dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 flex items-center justify-between px-4 lg:px-6 sticky top-0 z-30 shadow-sm">
        <div class="flex items-center gap-3">
          <button @click="sidebarOpen = !sidebarOpen" class="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300">
            <i class="pi pi-bars text-lg"></i>
          </button>
          <button
            @click="isCollapsed = !isCollapsed"
            class="hidden lg:flex items-center justify-center w-9 h-9 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-500 transition"
          >
            <i class="pi pi-bars text-base"></i>
          </button>
          <div class="flex items-center gap-2">
            <span class="px-2 py-0.5 rounded-md bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 text-[10px] font-bold uppercase tracking-wider">
              Mode Keuangan
            </span>
            <span class="text-xs lg:text-sm font-semibold text-slate-700 dark:text-slate-200">
              Sistem Treasury &amp; Layanan Keuangan Asy-Syuuraa
            </span>
          </div>
        </div>

        <ClientOnly>
          <div class="flex items-center gap-3">
            <div class="hidden sm:flex flex-col text-right">
              <span class="text-xs font-bold text-slate-800 dark:text-white">{{ authStore.user?.full_name || authStore.user?.name || 'Administrator' }}</span>
              <span class="text-[10px] text-slate-400 uppercase tracking-wider">{{ authStore.user?.role?.name || 'Keuangan' }}</span>
            </div>
            <Button severity="secondary" size="small" outlined class="!py-1.5 !px-3 text-xs" @click="handleLogout">
              <i class="pi pi-sign-out mr-1.5 text-xs"></i>
              Keluar
            </Button>
          </div>
        </ClientOnly>
      </header>

      <main class="p-4 lg:p-6 flex-1 min-w-0">
        <slot />
      </main>
    </div>

    <div v-show="sidebarOpen" @click="sidebarOpen = false" class="fixed inset-0 bg-black/50 z-40 lg:hidden"></div>
  </div>
</template>

<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'

const authStore = useAuthStore()
const sidebarOpen = ref(false)
const isCollapsed = ref(false)

const financeMenus = [
  { label: 'Dashboard Keuangan', icon: 'pi pi-home', to: '/dashboard/keuangan' },
  { label: 'Tagihan SPP (CMS BSI)', icon: 'pi pi-file-excel', to: '/dashboard/keuangan/tagihan' },
  { label: 'Buku & Seragam', icon: 'pi pi-shopping-bag', to: '/dashboard/keuangan/buku-seragam' },
]

function handleLogout() {
  authStore.logout()
  navigateTo('/login')
}
</script>
