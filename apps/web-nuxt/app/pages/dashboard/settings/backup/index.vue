<template>
  <div class="space-y-6">
    <!-- Header & Manual Trigger -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-slate-800 dark:text-white">Backup &amp; Retensi Database</h1>
        <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
          Cadangan otomatis database PostgreSQL terkompresi (.sql.gz) di luar server BiznetGio (Cloudflare R2 &amp; Google Drive).
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <Select
          v-model="selectedTier"
          :options="tierOptions"
          optionLabel="label"
          optionValue="value"
          class="w-44 text-xs"
          size="small"
        />
        <Button
          label="Backup Sekarang"
          icon="pi pi-cloud-upload"
          severity="primary"
          size="small"
          :loading="runningBackup"
          :disabled="!status?.r2_configured"
          @click="handleRunBackup"
        />
        <Button
          icon="pi pi-refresh"
          severity="secondary"
          outlined
          size="small"
          :loading="loading"
          title="Muat Ulang"
          @click="fetchStatus"
        />
      </div>
    </div>

    <!-- Status Overview Cards -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <!-- Cloudflare R2 -->
      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 shadow-sm border border-slate-200 dark:border-slate-700">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-semibold text-slate-500 dark:text-slate-400">Cloudflare R2 (Tahap 1)</span>
          <span
            class="px-2 py-0.5 rounded-full text-[10px] font-bold"
            :class="status?.r2_configured ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300' : 'bg-rose-100 text-rose-700'"
          >
            {{ status?.r2_configured ? 'Aktif' : 'Belum Diatur' }}
          </span>
        </div>
        <div class="text-sm font-bold text-slate-800 dark:text-white truncate">
          {{ status?.r2_bucket || '-' }}
        </div>
        <div class="text-[11px] text-slate-400 mt-1">
          {{ status?.total_files || 0 }} file • {{ formatBytes(status?.total_size_bytes || 0) }}
        </div>
      </div>

      <!-- Google Drive -->
      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 shadow-sm border border-slate-200 dark:border-slate-700">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-semibold text-slate-500 dark:text-slate-400">Google Drive (Tahap 2)</span>
          <span
            class="px-2 py-0.5 rounded-full text-[10px] font-bold"
            :class="status?.gdrive_configured ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'"
          >
            {{ status?.gdrive_configured ? 'Aktif' : 'Menunggu Setup' }}
          </span>
        </div>
        <div class="text-sm font-bold text-slate-800 dark:text-white">
          {{ status?.gdrive_configured ? 'Terhubung' : 'Tahap Berikutnya' }}
        </div>
        <div class="text-[11px] text-slate-400 mt-1">
          {{ status?.gdrive_status || 'OAuth2 Gmail' }}
        </div>
      </div>

      <!-- Jadwal Otomatis -->
      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 shadow-sm border border-slate-200 dark:border-slate-700">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-semibold text-slate-500 dark:text-slate-400">Jadwal Otomatis (WIB)</span>
          <i class="pi pi-clock text-blue-500 text-sm"></i>
        </div>
        <div class="text-xs font-semibold text-slate-800 dark:text-white space-y-0.5">
          <div>Harian: 02:00 WIB</div>
          <div>Pekanan: Minggu 02:30 WIB</div>
          <div>Bulanan: Tgl 1, 03:00 WIB</div>
        </div>
      </div>

      <!-- Kebijakan Retensi & Terakhir Sukses -->
      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 shadow-sm border border-slate-200 dark:border-slate-700">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-semibold text-slate-500 dark:text-slate-400">Retensi &amp; Backup Terakhir</span>
          <i class="pi pi-history text-emerald-500 text-sm"></i>
        </div>
        <div class="text-xs font-bold text-slate-800 dark:text-white">
          7 Harian • 4 Pekanan • 3 Bulanan
        </div>
        <div class="text-[11px] text-slate-400 mt-1 truncate">
          Terakhir: {{ status?.state?.last_success_at ? formatDate(status.state.last_success_at) : 'Belum pernah berjalan' }}
        </div>
      </div>
    </div>

    <!-- Backup Files per Tier -->
    <div class="bg-white dark:bg-slate-800 rounded-2xl p-5 shadow-sm border border-slate-200 dark:border-slate-700 space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-700 pb-3">
        <div class="flex flex-wrap gap-2">
          <button
            v-for="tab in tierTabs"
            :key="tab.value"
            @click="activeTab = tab.value"
            class="px-3.5 py-1.5 rounded-xl text-xs font-semibold transition flex items-center gap-2"
            :class="activeTab === tab.value
              ? 'bg-emerald-600 text-white shadow-sm'
              : 'bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'"
          >
            <span>{{ tab.label }}</span>
            <span
              class="px-1.5 py-0.5 rounded-md text-[10px]"
              :class="activeTab === tab.value ? 'bg-white/20 text-white' : 'bg-slate-200 dark:bg-slate-600 text-slate-700 dark:text-slate-200'"
            >
              {{ (status?.files?.[tab.value] || []).length }} / {{ tab.max }}
            </span>
          </button>
        </div>
        <span class="text-[11px] text-slate-400">
          File lama otomatis dihapus jika melebihi batas retensi
        </span>
      </div>

      <DataTable
        :value="currentFiles"
        :loading="loading"
        responsiveLayout="scroll"
        class="text-xs"
        stripedRows
      >
        <template #empty>
          <div class="p-8 text-center text-slate-400">
            <i class="pi pi-database text-3xl mb-2 text-slate-300"></i>
            <p>Belum ada file backup untuk kategori ini. Klik <strong>Backup Sekarang</strong> untuk uji coba.</p>
          </div>
        </template>

        <Column header="No." style="width: 55px">
          <template #body="{ index }">
            <span class="font-bold text-slate-500">{{ index + 1 }}</span>
          </template>
        </Column>

        <Column header="Nama File Backup" style="min-width: 240px">
          <template #body="{ data }">
            <div class="font-mono font-semibold text-slate-800 dark:text-white">{{ data.filename }}</div>
            <div class="text-[10px] text-slate-400 font-mono">{{ data.key }}</div>
          </template>
        </Column>

        <Column header="Waktu Dibuat (WIB)" style="min-width: 170px">
          <template #body="{ data }">
            <span class="text-slate-600 dark:text-slate-300">{{ formatDate(data.last_modified) }}</span>
          </template>
        </Column>

        <Column header="Ukuran" style="width: 110px">
          <template #body="{ data }">
            <span class="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-700 font-mono text-[11px]">
              {{ formatBytes(data.size_bytes) }}
            </span>
          </template>
        </Column>

        <Column header="Aksi" style="width: 160px">
          <template #body="{ data }">
            <div class="flex items-center gap-1.5">
              <Button
                icon="pi pi-download"
                label="Unduh"
                size="small"
                severity="secondary"
                outlined
                class="!py-1 !px-2.5 text-[11px]"
                @click="handleDownload(data.key)"
              />
              <Button
                icon="pi pi-trash"
                size="small"
                severity="danger"
                text
                class="!py-1 !px-2"
                title="Hapus Backup"
                @click="handleDelete(data)"
              />
            </div>
          </template>
        </Column>
      </DataTable>
    </div>

    <!-- Execution Logs -->
    <div class="bg-white dark:bg-slate-800 rounded-2xl p-5 shadow-sm border border-slate-200 dark:border-slate-700 space-y-3">
      <h2 class="text-sm font-bold text-slate-800 dark:text-white">Riwayat Eksekusi Backup Terbaru</h2>
      <DataTable
        :value="status?.logs || []"
        :loading="loading"
        responsiveLayout="scroll"
        class="text-xs"
        stripedRows
        :rows="10"
        :paginator="(status?.logs?.length || 0) > 10"
      >
        <template #empty>
          <div class="p-6 text-center text-slate-400">Belum ada riwayat eksekusi backup.</div>
        </template>

        <Column header="Waktu (WIB)" style="min-width: 165px">
          <template #body="{ data }">
            {{ formatDate(data.timestamp) }}
          </template>
        </Column>

        <Column header="Kategori" style="width: 100px">
          <template #body="{ data }">
            <span class="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300">
              {{ data.tier }}
            </span>
          </template>
        </Column>

        <Column header="Pemicu" style="width: 100px">
          <template #body="{ data }">
            <span class="text-slate-600 dark:text-slate-300 capitalize">{{ data.trigger === 'scheduled' ? 'Otomatis' : 'Manual' }}</span>
          </template>
        </Column>

        <Column header="Status" style="width: 100px">
          <template #body="{ data }">
            <span
              class="px-2 py-0.5 rounded text-[10px] font-bold"
              :class="data.status === 'success' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'"
            >
              {{ data.status === 'success' ? 'Berhasil' : 'Gagal' }}
            </span>
          </template>
        </Column>

        <Column header="Detail" style="min-width: 240px">
          <template #body="{ data }">
            <div v-if="data.status === 'success'">
              <span class="font-mono text-slate-700 dark:text-slate-200">{{ data.filename }}</span>
              <span class="text-slate-400 ml-1">({{ formatBytes(data.size_bytes) }}, {{ (data.duration_ms / 1000).toFixed(1) }}s)</span>
              <div v-if="data.pruned_count > 0" class="text-[10px] text-amber-600 dark:text-amber-400 mt-0.5">
                Rotasi: {{ data.pruned_count }} file lama dihapus
              </div>
            </div>
            <div v-else class="text-rose-600 dark:text-rose-400">
              {{ data.error || 'Terjadi kesalahan' }}
            </div>
          </template>
        </Column>
      </DataTable>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useToast } from 'primevue/usetoast'

definePageMeta({ layout: 'dashboard' })

const api = useApi()
const toast = useToast()

const loading = ref(false)
const runningBackup = ref(false)
const status = ref<any>(null)
const selectedTier = ref('daily')
const activeTab = ref<'daily' | 'weekly' | 'monthly'>('daily')

const tierOptions = [
  { label: 'Backup Harian (Daily)', value: 'daily' },
  { label: 'Backup Pekanan (Weekly)', value: 'weekly' },
  { label: 'Backup Bulanan (Monthly)', value: 'monthly' },
]

const tierTabs = [
  { label: 'Harian (Daily)', value: 'daily' as const, max: 7 },
  { label: 'Pekanan (Weekly)', value: 'weekly' as const, max: 4 },
  { label: 'Bulanan (Monthly)', value: 'monthly' as const, max: 3 },
]

const currentFiles = computed(() => {
  return status.value?.files?.[activeTab.value] || []
})

function formatBytes(bytes: number) {
  if (!bytes || bytes <= 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  return `${(bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 2)} ${units[i]}`
}

function formatDate(isoStr?: string) {
  if (!isoStr) return '-'
  try {
    return new Date(isoStr).toLocaleString('id-ID', {
      timeZone: 'Asia/Jakarta',
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  } catch {
    return isoStr
  }
}

async function fetchStatus() {
  loading.value = true
  try {
    status.value = await api.get('/system/backup/status')
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'Gagal Memuat Status Backup',
      detail: err?.data?.detail || err?.message || 'Terjadi kesalahan',
      life: 4000,
    })
  } finally {
    loading.value = false
  }
}

async function handleRunBackup() {
  runningBackup.value = true
  try {
    const res: any = await api.post('/system/backup/run', { tier: selectedTier.value })
    toast.add({
      severity: 'success',
      summary: 'Backup Berhasil',
      detail: res?.message || 'Database berhasil dibackup ke Cloudflare R2.',
      life: 4000,
    })
    activeTab.value = selectedTier.value as any
    await fetchStatus()
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'Backup Gagal',
      detail: err?.data?.detail || err?.message || 'Gagal menjalankan backup.',
      life: 5000,
    })
  } finally {
    runningBackup.value = false
  }
}

async function handleDownload(key: string) {
  try {
    const res: any = await api.get('/system/backup/download-url', { params: { key } })
    if (res?.url) {
      window.open(res.url, '_blank')
    }
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'Gagal Mengunduh',
      detail: err?.data?.detail || err?.message || 'Tidak dapat membuat tautan unduh.',
      life: 4000,
    })
  }
}

async function handleDelete(item: any) {
  if (!confirm(`Hapus file backup "${item.filename}" dari Cloudflare R2?`)) return
  try {
    await api.delete('/system/backup/file', { params: { key: item.key } })
    toast.add({
      severity: 'success',
      summary: 'Terhapus',
      detail: `File ${item.filename} telah dihapus.`,
      life: 3000,
    })
    await fetchStatus()
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'Gagal Menghapus',
      detail: err?.data?.detail || err?.message || 'Gagal menghapus file.',
      life: 4000,
    })
  }
}

onMounted(() => {
  fetchStatus()
})
</script>
