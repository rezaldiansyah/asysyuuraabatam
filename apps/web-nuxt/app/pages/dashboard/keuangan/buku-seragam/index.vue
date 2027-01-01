<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-slate-800 dark:text-white flex items-center gap-2">
          <i class="pi pi-shopping-bag text-emerald-600"></i>
          Buku &amp; Seragam Siswa
        </h1>
        <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
          Kelola master data buku &amp; seragam, kontrol stok, pesanan aktif hingga serah terima, dan riwayat pesanan.
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <Button
          label="Tambah Item Stok"
          icon="pi pi-box"
          severity="secondary"
          outlined
          size="small"
          class="text-xs"
          @click="openItemDialog(null)"
        />
        <Button
          label="Buat Pesanan Baru"
          icon="pi pi-plus"
          severity="success"
          size="small"
          class="text-xs"
          @click="openOrderDialog"
        />
      </div>
    </div>

    <!-- Summary Cards -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 border border-slate-200 dark:border-slate-700 shadow-sm">
        <div class="text-xs text-slate-500">Total Master Item</div>
        <div class="text-2xl font-bold text-slate-800 dark:text-white mt-1">{{ summary?.total_items || 0 }}</div>
        <div class="text-[11px] text-slate-400 mt-0.5">
          {{ summary?.total_books || 0 }} Buku • {{ summary?.total_uniforms || 0 }} Seragam
        </div>
      </div>

      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 border border-slate-200 dark:border-slate-700 shadow-sm">
        <div class="text-xs text-slate-500">Stok Menipis</div>
        <div
          class="text-2xl font-bold mt-1"
          :class="(summary?.low_stock_count || 0) > 0 ? 'text-amber-600' : 'text-emerald-600'"
        >
          {{ summary?.low_stock_count || 0 }}
        </div>
        <div class="text-[11px] text-slate-400 mt-0.5">Item &le; batas stok minimum</div>
      </div>

      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 border border-slate-200 dark:border-slate-700 shadow-sm">
        <div class="text-xs text-slate-500">Pesanan Berjalan</div>
        <div class="text-2xl font-bold text-blue-600 mt-1">{{ summary?.active_orders_count || 0 }}</div>
        <div class="text-[11px] text-slate-400 mt-0.5">Menunggu bayar / siap diambil</div>
      </div>

      <div class="bg-white dark:bg-slate-800 rounded-2xl p-4 border border-slate-200 dark:border-slate-700 shadow-sm">
        <div class="text-xs text-slate-500">Total Pemasukan Lunas</div>
        <div class="text-xl font-bold text-emerald-600 mt-1">
          Rp {{ (summary?.paid_revenue || 0).toLocaleString('id-ID') }}
        </div>
        <div class="text-[11px] text-slate-400 mt-0.5">{{ summary?.completed_orders_count || 0 }} pesanan selesai serah terima</div>
      </div>
    </div>

    <!-- Sub-Menu Tabs -->
    <div class="bg-white dark:bg-slate-800 rounded-2xl p-5 border border-slate-200 dark:border-slate-700 shadow-sm space-y-4">
      <div class="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-700 pb-3">
        <button
          v-for="tab in tabs"
          :key="tab.value"
          @click="activeTab = tab.value"
          class="px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2"
          :class="activeTab === tab.value
            ? 'bg-emerald-600 text-white shadow-sm'
            : 'bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-200'"
        >
          <i :class="tab.icon"></i>
          <span>{{ tab.label }}</span>
        </button>
      </div>

      <!-- TAB 1: PESANAN AKTIF & STATUS -->
      <div v-if="activeTab === 'orders'" class="space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <InputText v-model="orderSearch" placeholder="Cari No. Order / Nama Siswa..." size="small" class="text-xs" />
          <Select
            v-model="orderStatusFilter"
            :options="activeOrderStatusOptions"
            optionLabel="label"
            optionValue="value"
            placeholder="Semua Status Aktif"
            showClear
            size="small"
            class="text-xs"
          />
          <Select
            v-model="orderUnitFilter"
            :options="units"
            optionLabel="name"
            optionValue="id"
            placeholder="Semua Unit"
            showClear
            size="small"
            class="text-xs"
          />
        </div>

        <DataTable :value="filteredActiveOrders" :loading="loadingOrders" stripedRows paginator :rows="10" class="text-xs" responsiveLayout="scroll">
          <template #empty>
            <div class="p-8 text-center text-slate-400">Belum ada pesanan aktif. Klik <strong>Buat Pesanan Baru</strong> untuk mencatat order siswa.</div>
          </template>
          <Column header="No. Order" style="width: 145px">
            <template #body="{ data }">
              <div class="font-mono font-bold text-slate-800 dark:text-white">{{ data.order_number }}</div>
              <div class="text-[10px] text-slate-400">{{ formatDate(data.created_at) }}</div>
            </template>
          </Column>
          <Column header="Siswa">
            <template #body="{ data }">
              <div class="font-semibold text-slate-800 dark:text-white">{{ data.student_name }}</div>
              <div class="text-[10px] text-slate-400">{{ data.unit_name }} {{ data.classroom_name ? `• Kelas ${data.classroom_name}` : '' }}</div>
            </template>
          </Column>
          <Column header="Item Dipesan" style="min-width: 200px">
            <template #body="{ data }">
              <div v-for="it in data.items" :key="it.id" class="text-[11px]">
                • {{ it.item_name }} <span v-if="it.variant" class="text-slate-400">({{ it.variant }})</span> <strong>x{{ it.qty }}</strong>
              </div>
            </template>
          </Column>
          <Column header="Total" style="width: 120px">
            <template #body="{ data }">
              <span class="font-bold">Rp {{ (data.total_amount || 0).toLocaleString('id-ID') }}</span>
            </template>
          </Column>
          <Column header="Status" style="width: 140px">
            <template #body="{ data }">
              <Tag :value="formatStatusLabel(data.status)" :severity="getStatusSeverity(data.status)" class="text-[10px]" />
            </template>
          </Column>
          <Column header="Aksi" style="width: 180px">
            <template #body="{ data }">
              <div class="flex items-center gap-1.5">
                <Button label="Ubah Status" icon="pi pi-sync" size="small" severity="primary" outlined class="!py-1 !px-2 text-[11px]" @click="openStatusModal(data)" />
                <Button icon="pi pi-history" size="small" severity="secondary" text title="Lihat Detail & Timeline" @click="openOrderDetail(data.id)" />
              </div>
            </template>
          </Column>
        </DataTable>
      </div>

      <!-- TAB 2: MASTER DATA & STOK -->
      <div v-else-if="activeTab === 'items'" class="space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <InputText v-model="itemSearch" placeholder="Cari nama item / SKU / varian..." size="small" class="text-xs" />
          <Select
            v-model="itemTypeFilter"
            :options="[{ label: 'Buku', value: 'BUKU' }, { label: 'Seragam', value: 'SERAGAM' }]"
            optionLabel="label"
            optionValue="value"
            placeholder="Semua Jenis (Buku & Seragam)"
            showClear
            size="small"
            class="text-xs"
          />
          <Select
            v-model="itemUnitFilter"
            :options="units"
            optionLabel="name"
            optionValue="id"
            placeholder="Semua Unit"
            showClear
            size="small"
            class="text-xs"
          />
        </div>

        <DataTable :value="filteredItems" :loading="loadingItems" stripedRows paginator :rows="10" class="text-xs" responsiveLayout="scroll">
          <template #empty>
            <div class="p-8 text-center text-slate-400">Belum ada master item buku atau seragam.</div>
          </template>
          <Column header="Jenis" style="width: 95px">
            <template #body="{ data }">
              <Tag :value="data.item_type" :severity="data.item_type === 'BUKU' ? 'info' : 'warn'" class="text-[10px]" />
            </template>
          </Column>
          <Column header="Nama Item &amp; Varian">
            <template #body="{ data }">
              <div class="font-bold text-slate-800 dark:text-white">{{ data.name }}</div>
              <div class="text-[10px] text-slate-400">
                {{ data.unit_name }} {{ data.variant ? `• Varian: ${data.variant}` : '' }} {{ data.sku ? `• SKU: ${data.sku}` : '' }}
              </div>
            </template>
          </Column>
          <Column header="Harga" style="width: 120px">
            <template #body="{ data }">
              <span class="font-semibold">Rp {{ (data.price || 0).toLocaleString('id-ID') }}</span>
            </template>
          </Column>
          <Column header="Stok" style="width: 110px">
            <template #body="{ data }">
              <span
                class="px-2 py-0.5 rounded font-mono font-bold text-xs"
                :class="data.is_low_stock ? 'bg-rose-100 text-rose-700' : 'bg-emerald-100 text-emerald-700'"
              >
                {{ data.stock }}
              </span>
              <span v-if="data.is_low_stock" class="text-[10px] text-rose-500 block mt-0.5">Menipis!</span>
            </template>
          </Column>
          <Column header="Aksi" style="width: 190px">
            <template #body="{ data }">
              <div class="flex items-center gap-1">
                <Button label="Stok" icon="pi pi-plus-circle" size="small" severity="success" outlined class="!py-1 !px-2 text-[11px]" @click="openStockModal(data)" />
                <Button icon="pi pi-history" size="small" severity="secondary" text title="Riwayat Stok" @click="openStockLogsModal(data)" />
                <Button icon="pi pi-pencil" size="small" severity="secondary" text title="Edit Item" @click="openItemDialog(data)" />
              </div>
            </template>
          </Column>
        </DataTable>
      </div>

      <!-- TAB 3: RIWAYAT PESANAN (SERAH TERIMA & BATAL) -->
      <div v-else-if="activeTab === 'history'" class="space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <InputText v-model="historySearch" placeholder="Cari No. Order / Nama Siswa..." size="small" class="text-xs" />
          <Select
            v-model="historyStatusFilter"
            :options="[{ label: 'Sudah Serah Terima', value: 'SERAH_TERIMA' }, { label: 'Dibatalkan', value: 'DIBATALKAN' }]"
            optionLabel="label"
            optionValue="value"
            placeholder="Semua Riwayat"
            showClear
            size="small"
            class="text-xs"
          />
        </div>

        <DataTable :value="filteredHistoryOrders" :loading="loadingOrders" stripedRows paginator :rows="10" class="text-xs" responsiveLayout="scroll">
          <template #empty>
            <div class="p-8 text-center text-slate-400">Belum ada riwayat pesanan selesai atau dibatalkan.</div>
          </template>
          <Column header="No. Order" style="width: 145px">
            <template #body="{ data }">
              <div class="font-mono font-bold">{{ data.order_number }}</div>
              <div class="text-[10px] text-slate-400">{{ formatDate(data.created_at) }}</div>
            </template>
          </Column>
          <Column header="Siswa">
            <template #body="{ data }">
              <div class="font-semibold">{{ data.student_name }}</div>
              <div class="text-[10px] text-slate-400">{{ data.unit_name }}</div>
            </template>
          </Column>
          <Column header="Total" style="width: 120px">
            <template #body="{ data }">
              <span class="font-bold">Rp {{ (data.total_amount || 0).toLocaleString('id-ID') }}</span>
            </template>
          </Column>
          <Column header="Status &amp; Serah Terima">
            <template #body="{ data }">
              <Tag :value="formatStatusLabel(data.status)" :severity="getStatusSeverity(data.status)" class="text-[10px]" />
              <div v-if="data.handover_at" class="text-[10px] text-slate-500 mt-1">
                Diterima: <strong>{{ data.receiver_name || '-' }}</strong> ({{ formatDate(data.handover_at) }})
              </div>
            </template>
          </Column>
          <Column header="Detail" style="width: 90px">
            <template #body="{ data }">
              <Button icon="pi pi-eye" size="small" severity="info" text @click="openOrderDetail(data.id)" />
            </template>
          </Column>
        </DataTable>
      </div>
    </div>

    <!-- Modal: Tambah / Edit Item -->
    <Dialog v-model:visible="showItemDialog" :header="editingItem ? 'Edit Item Buku / Seragam' : 'Tambah Item Buku / Seragam'" :style="{ width: '500px' }" modal>
      <form @submit.prevent="saveItem" class="space-y-3 pt-2 text-xs">
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold mb-1">Jenis Item *</label>
            <Select v-model="itemForm.item_type" :options="[{ label: 'Buku', value: 'BUKU' }, { label: 'Seragam', value: 'SERAGAM' }]" optionLabel="label" optionValue="value" class="w-full text-xs" />
          </div>
          <div>
            <label class="block font-semibold mb-1">Unit Sekolah</label>
            <Select v-model="itemForm.unit_id" :options="units" optionLabel="name" optionValue="id" placeholder="Semua Unit" showClear class="w-full text-xs" />
          </div>
        </div>
        <div>
          <label class="block font-semibold mb-1">Nama Item *</label>
          <InputText v-model="itemForm.name" placeholder="Contoh: Paket Buku Kelas 1 / Seragam Batik SDIT" class="w-full text-xs" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold mb-1">Varian / Ukuran</label>
            <InputText v-model="itemForm.variant" placeholder="Contoh: M / L / Paket Ganjil" class="w-full text-xs" />
          </div>
          <div>
            <label class="block font-semibold mb-1">Kode / SKU</label>
            <InputText v-model="itemForm.sku" placeholder="Opsional" class="w-full text-xs" />
          </div>
        </div>
        <div class="grid grid-cols-3 gap-3">
          <div>
            <label class="block font-semibold mb-1">Harga (Rp) *</label>
            <InputNumber v-model="itemForm.price" :min="0" class="w-full text-xs" />
          </div>
          <div v-if="!editingItem">
            <label class="block font-semibold mb-1">Stok Awal</label>
            <InputNumber v-model="itemForm.stock" :min="0" class="w-full text-xs" />
          </div>
          <div>
            <label class="block font-semibold mb-1">Min. Stok</label>
            <InputNumber v-model="itemForm.min_stock" :min="0" class="w-full text-xs" />
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-3 border-t">
          <Button type="button" label="Batal" severity="secondary" size="small" @click="showItemDialog = false" />
          <Button type="submit" label="Simpan" severity="success" size="small" :loading="savingItem" />
        </div>
      </form>
    </Dialog>

    <!-- Modal: Restock / Adjust Stock -->
    <Dialog v-model:visible="showStockDialog" :header="`Atur Stok - ${selectedItem?.name || ''}`" :style="{ width: '420px' }" modal>
      <form @submit.prevent="submitStockAdjust" class="space-y-3 pt-2 text-xs">
        <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border">
          Stok Saat Ini: <strong class="text-sm">{{ selectedItem?.stock || 0 }}</strong>
        </div>
        <div>
          <label class="block font-semibold mb-1">Perubahan Jumlah (+ tambah / - kurangi) *</label>
          <InputNumber v-model="stockForm.change_qty" class="w-full text-xs" showButtons />
        </div>
        <div>
          <label class="block font-semibold mb-1">Alasan</label>
          <Select v-model="stockForm.reason" :options="['RESTOCK', 'ADJUSTMENT']" class="w-full text-xs" />
        </div>
        <div>
          <label class="block font-semibold mb-1">Catatan</label>
          <InputText v-model="stockForm.notes" placeholder="Contoh: Barang masuk dari penerbit" class="w-full text-xs" />
        </div>
        <div class="flex justify-end gap-2 pt-3 border-t">
          <Button type="button" label="Batal" severity="secondary" size="small" @click="showStockDialog = false" />
          <Button type="submit" label="Simpan Stok" severity="success" size="small" :loading="savingStock" />
        </div>
      </form>
    </Dialog>

    <!-- Modal: Stock Logs -->
    <Dialog v-model:visible="showStockLogsDialog" :header="`Riwayat Stok - ${selectedItem?.name || ''}`" :style="{ width: '580px' }" modal>
      <DataTable :value="stockLogs" stripedRows class="text-xs">
        <template #empty><div class="p-4 text-center text-slate-400">Belum ada riwayat stok.</div></template>
        <Column header="Waktu"><template #body="{ data }">{{ formatDate(data.created_at) }}</template></Column>
        <Column header="Perubahan">
          <template #body="{ data }">
            <span :class="data.change_qty >= 0 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'">
              {{ data.change_qty >= 0 ? `+${data.change_qty}` : data.change_qty }}
            </span>
          </template>
        </Column>
        <Column field="balance_after" header="Saldo Akhir" />
        <Column field="reason" header="Alasan" />
        <Column field="notes" header="Catatan" />
      </DataTable>
    </Dialog>

    <!-- Modal: Buat Pesanan Baru -->
    <Dialog v-model:visible="showOrderDialog" header="Buat Pesanan Buku / Seragam" :style="{ width: '640px', maxWidth: '95vw' }" modal>
      <form @submit.prevent="submitCreateOrder" class="space-y-4 pt-2 text-xs">
        <div>
          <label class="block font-semibold mb-1">Pilih Siswa *</label>
          <Select
            v-model="orderForm.student_id"
            :options="students"
            optionLabel="label"
            optionValue="id"
            filter
            placeholder="Cari nama atau NIS siswa..."
            class="w-full text-xs"
          />
        </div>

        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <label class="font-semibold">Daftar Item Pesanan *</label>
            <Button type="button" label="+ Tambah Baris" size="small" text @click="addOrderLine" />
          </div>
          <div v-for="(line, idx) in orderForm.items" :key="idx" class="grid grid-cols-12 gap-2 items-center">
            <div class="col-span-8">
              <Select
                v-model="line.item_id"
                :options="availableOrderItems"
                optionLabel="label"
                optionValue="id"
                filter
                placeholder="Pilih buku / seragam..."
                class="w-full text-xs"
              />
            </div>
            <div class="col-span-3">
              <InputNumber v-model="line.qty" :min="1" class="w-full text-xs" showButtons />
            </div>
            <div class="col-span-1 text-right">
              <Button v-if="orderForm.items.length > 1" icon="pi pi-times" severity="danger" text size="small" @click="orderForm.items.splice(idx, 1)" />
            </div>
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold mb-1">Status Awal Pesanan</label>
            <Select v-model="orderForm.initial_status" :options="initialStatusOptions" optionLabel="label" optionValue="value" class="w-full text-xs" />
          </div>
          <div>
            <label class="block font-semibold mb-1">Metode Pembayaran (Opsional)</label>
            <Select v-model="orderForm.payment_method" :options="['TUNAI', 'TRANSFER_BSI']" placeholder="Pilih jika sudah bayar" showClear class="w-full text-xs" />
          </div>
        </div>

        <div>
          <label class="block font-semibold mb-1">Catatan</label>
          <InputText v-model="orderForm.notes" placeholder="Catatan tambahan (opsional)" class="w-full text-xs" />
        </div>

        <div class="flex justify-end gap-2 pt-3 border-t">
          <Button type="button" label="Batal" severity="secondary" size="small" @click="showOrderDialog = false" />
          <Button type="submit" label="Simpan Pesanan" icon="pi pi-check" severity="success" size="small" :loading="savingOrder" />
        </div>
      </form>
    </Dialog>

    <!-- Modal: Update Status Pesanan -->
    <Dialog v-model:visible="showStatusModal" :header="`Ubah Status - ${selectedOrder?.order_number || ''}`" :style="{ width: '460px' }" modal>
      <form @submit.prevent="submitStatusUpdate" class="space-y-3 pt-2 text-xs">
        <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border">
          <div>Siswa: <strong>{{ selectedOrder?.student_name }}</strong></div>
          <div>Status Saat Ini: <Tag :value="formatStatusLabel(selectedOrder?.status)" :severity="getStatusSeverity(selectedOrder?.status)" class="text-[10px] ml-1" /></div>
        </div>
        <div>
          <label class="block font-semibold mb-1">Status Baru *</label>
          <Select v-model="statusForm.status" :options="allStatusOptions" optionLabel="label" optionValue="value" class="w-full text-xs" />
        </div>
        <div v-if="statusForm.status === 'LUNAS'">
          <label class="block font-semibold mb-1">Metode Pembayaran</label>
          <Select v-model="statusForm.payment_method" :options="['TUNAI', 'TRANSFER_BSI']" class="w-full text-xs" />
        </div>
        <div v-if="statusForm.status === 'SERAH_TERIMA'">
          <label class="block font-semibold mb-1">Nama Penerima (Wali / Siswa) *</label>
          <InputText v-model="statusForm.receiver_name" placeholder="Nama orang tua / siswa yang menerima" class="w-full text-xs" />
        </div>
        <div>
          <label class="block font-semibold mb-1">Catatan Perubahan Status</label>
          <InputText v-model="statusForm.notes" placeholder="Contoh: Pembayaran lunas / sudah diserahkan" class="w-full text-xs" />
        </div>
        <div class="flex justify-end gap-2 pt-3 border-t">
          <Button type="button" label="Batal" severity="secondary" size="small" @click="showStatusModal = false" />
          <Button type="submit" label="Simpan Status" severity="success" size="small" :loading="updatingStatus" />
        </div>
      </form>
    </Dialog>

    <!-- Modal: Detail & Timeline Pesanan -->
    <Dialog v-model:visible="showOrderDetailModal" :header="`Detail Pesanan ${orderDetail?.order_number || ''}`" :style="{ width: '600px', maxWidth: '95vw' }" modal>
      <div v-if="orderDetail" class="space-y-4 pt-2 text-xs">
        <div class="grid grid-cols-2 gap-3 p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border">
          <div><span class="text-slate-400">Siswa:</span> <strong>{{ orderDetail.student_name }}</strong></div>
          <div><span class="text-slate-400">Status:</span> <Tag :value="formatStatusLabel(orderDetail.status)" :severity="getStatusSeverity(orderDetail.status)" class="text-[10px]" /></div>
          <div><span class="text-slate-400">Total:</span> <strong>Rp {{ (orderDetail.total_amount || 0).toLocaleString('id-ID') }}</strong></div>
          <div><span class="text-slate-400">Penerima:</span> <strong>{{ orderDetail.receiver_name || '-' }}</strong></div>
        </div>

        <div>
          <div class="font-bold mb-1.5">Rincian Item</div>
          <DataTable :value="orderDetail.items || []" class="text-xs">
            <Column field="item_name" header="Item" />
            <Column field="variant" header="Varian" />
            <Column field="qty" header="Qty" />
            <Column header="Subtotal">
              <template #body="{ data }">Rp {{ (data.subtotal || 0).toLocaleString('id-ID') }}</template>
            </Column>
          </DataTable>
        </div>

        <div>
          <div class="font-bold mb-2">Timeline Perubahan Status</div>
          <div class="space-y-2 border-l-2 border-emerald-500 pl-3">
            <div v-for="lg in orderDetail.status_logs || []" :key="lg.id" class="pb-2">
              <div class="font-semibold text-slate-800 dark:text-white">
                {{ formatStatusLabel(lg.to_status) }}
                <span class="text-[10px] text-slate-400 font-normal ml-1">({{ formatDate(lg.changed_at) }})</span>
              </div>
              <div class="text-[11px] text-slate-500">{{ lg.notes || '-' }} • Oleh: {{ lg.changed_by || '-' }}</div>
            </div>
          </div>
        </div>
      </div>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { useToast } from 'primevue/usetoast'

definePageMeta({ layout: 'finance' })

const api = useApi()
const toast = useToast()

const activeTab = ref<'orders' | 'items' | 'history'>('orders')
const tabs = [
  { label: 'Pesanan & Status', value: 'orders' as const, icon: 'pi pi-shopping-cart' },
  { label: 'Master Data & Stok', value: 'items' as const, icon: 'pi pi-box' },
  { label: 'Riwayat Pesanan', value: 'history' as const, icon: 'pi pi-history' },
]

const summary = ref<any>(null)
const items = ref<any[]>([])
const orders = ref<any[]>([])
const units = ref<any[]>([])
const students = ref<any[]>([])
const loadingItems = ref(false)
const loadingOrders = ref(false)

// Filters
const orderSearch = ref('')
const orderStatusFilter = ref<string | null>(null)
const orderUnitFilter = ref<number | null>(null)
const itemSearch = ref('')
const itemTypeFilter = ref<string | null>(null)
const itemUnitFilter = ref<number | null>(null)
const historySearch = ref('')
const historyStatusFilter = ref<string | null>(null)

const allStatusOptions = [
  { label: 'Order Masuk', value: 'ORDER_MASUK' },
  { label: 'Menunggu Pembayaran', value: 'MENUNGGU_BAYAR' },
  { label: 'Lunas', value: 'LUNAS' },
  { label: 'Siap Diambil', value: 'SIAP_DIAMBIL' },
  { label: 'Sudah Serah Terima', value: 'SERAH_TERIMA' },
  { label: 'Dibatalkan', value: 'DIBATALKAN' },
]

const activeOrderStatusOptions = allStatusOptions.filter(s => !['SERAH_TERIMA', 'DIBATALKAN'].includes(s.value))
const initialStatusOptions = allStatusOptions.filter(s => ['ORDER_MASUK', 'MENUNGGU_BAYAR', 'LUNAS'].includes(s.value))

// Modals
const showItemDialog = ref(false)
const editingItem = ref<any>(null)
const savingItem = ref(false)
const itemForm = reactive({
  name: '',
  item_type: 'BUKU',
  sku: '',
  unit_id: null as number | null,
  variant: '',
  price: 0,
  stock: 0,
  min_stock: 5,
})

const showStockDialog = ref(false)
const showStockLogsDialog = ref(false)
const selectedItem = ref<any>(null)
const stockLogs = ref<any[]>([])
const savingStock = ref(false)
const stockForm = reactive({
  change_qty: 0,
  reason: 'RESTOCK',
  notes: '',
})

const showOrderDialog = ref(false)
const savingOrder = ref(false)
const orderForm = reactive({
  student_id: null as number | null,
  initial_status: 'ORDER_MASUK',
  payment_method: null as string | null,
  notes: '',
  items: [{ item_id: null as number | null, qty: 1 }],
})

const showStatusModal = ref(false)
const selectedOrder = ref<any>(null)
const updatingStatus = ref(false)
const statusForm = reactive({
  status: 'LUNAS',
  payment_method: 'TUNAI',
  receiver_name: '',
  notes: '',
})

const showOrderDetailModal = ref(false)
const orderDetail = ref<any>(null)

const filteredItems = computed(() => {
  const q = itemSearch.value.toLowerCase().trim()
  return items.value.filter(it => {
    if (itemTypeFilter.value && it.item_type !== itemTypeFilter.value) return false
    if (itemUnitFilter.value && it.unit_id !== itemUnitFilter.value) return false
    if (q) {
      const mName = (it.name || '').toLowerCase().includes(q)
      const mSku = (it.sku || '').toLowerCase().includes(q)
      const mVar = (it.variant || '').toLowerCase().includes(q)
      if (!mName && !mSku && !mVar) return false
    }
    return true
  })
})

const filteredActiveOrders = computed(() => {
  const q = orderSearch.value.toLowerCase().trim()
  return orders.value.filter(o => {
    if (['SERAH_TERIMA', 'DIBATALKAN'].includes(o.status)) return false
    if (orderStatusFilter.value && o.status !== orderStatusFilter.value) return false
    if (orderUnitFilter.value && o.unit_id !== orderUnitFilter.value) return false
    if (q) {
      if (!(o.order_number || '').toLowerCase().includes(q) && !(o.student_name || '').toLowerCase().includes(q)) return false
    }
    return true
  })
})

const filteredHistoryOrders = computed(() => {
  const q = historySearch.value.toLowerCase().trim()
  return orders.value.filter(o => {
    if (!['SERAH_TERIMA', 'DIBATALKAN'].includes(o.status)) return false
    if (historyStatusFilter.value && o.status !== historyStatusFilter.value) return false
    if (q) {
      if (!(o.order_number || '').toLowerCase().includes(q) && !(o.student_name || '').toLowerCase().includes(q)) return false
    }
    return true
  })
})

const availableOrderItems = computed(() => {
  return items.value
    .filter(it => it.stock > 0)
    .map(it => ({
      ...it,
      label: `[${it.item_type}] ${it.name}${it.variant ? ` (${it.variant})` : ''} — Rp ${it.price.toLocaleString('id-ID')} (Stok: ${it.stock})`,
    }))
})

function formatStatusLabel(status?: string) {
  return allStatusOptions.find(s => s.value === status)?.label || status || '-'
}

function getStatusSeverity(status?: string) {
  switch (status) {
    case 'ORDER_MASUK': return 'info'
    case 'MENUNGGU_BAYAR': return 'warn'
    case 'LUNAS': return 'success'
    case 'SIAP_DIAMBIL': return 'contrast'
    case 'SERAH_TERIMA': return 'success'
    case 'DIBATALKAN': return 'danger'
    default: return 'secondary'
  }
}

function formatDate(iso?: string) {
  if (!iso) return '-'
  try {
    return new Date(iso).toLocaleString('id-ID', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}

async function fetchAll() {
  loadingItems.value = true
  loadingOrders.value = true
  try {
    const [sumRes, itemRes, orderRes] = await Promise.all([
      api.get('/finance/store/summary'),
      api.get<any[]>('/finance/store/items'),
      api.get<any[]>('/finance/store/orders'),
    ])
    summary.value = sumRes
    items.value = itemRes || []
    orders.value = orderRes || []
  } catch (err: any) {
    toast.add({ severity: 'error', summary: 'Gagal', detail: err?.data?.detail || 'Gagal memuat data buku & seragam', life: 3000 })
  } finally {
    loadingItems.value = false
    loadingOrders.value = false
  }
}

function openItemDialog(item: any) {
  editingItem.value = item
  if (item) {
    itemForm.name = item.name
    itemForm.item_type = item.item_type
    itemForm.sku = item.sku || ''
    itemForm.unit_id = item.unit_id
    itemForm.variant = item.variant || ''
    itemForm.price = item.price
    itemForm.min_stock = item.min_stock
  } else {
    itemForm.name = ''
    itemForm.item_type = 'BUKU'
    itemForm.sku = ''
    itemForm.unit_id = null
    itemForm.variant = ''
    itemForm.price = 0
    itemForm.stock = 0
    itemForm.min_stock = 5
  }
  showItemDialog.value = true
}

async function saveItem() {
  if (!itemForm.name.trim()) return
  savingItem.value = true
  try {
    if (editingItem.value) {
      await api.put(`/finance/store/items/${editingItem.value.id}`, itemForm)
      toast.add({ severity: 'success', summary: 'Berhasil', detail: 'Item diperbarui', life: 3000 })
    } else {
      await api.post('/finance/store/items', itemForm)
      toast.add({ severity: 'success', summary: 'Berhasil', detail: 'Item ditambahkan', life: 3000 })
    }
    showItemDialog.value = false
    fetchAll()
  } catch (err: any) {
    toast.add({ severity: 'error', summary: 'Gagal', detail: err?.data?.detail || 'Gagal menyimpan item', life: 4000 })
  } finally {
    savingItem.value = false
  }
}

function openStockModal(item: any) {
  selectedItem.value = item
  stockForm.change_qty = 0
  stockForm.reason = 'RESTOCK'
  stockForm.notes = ''
  showStockDialog.value = true
}

async function submitStockAdjust() {
  if (!selectedItem.value || stockForm.change_qty === 0) return
  savingStock.value = true
  try {
    await api.post(`/finance/store/items/${selectedItem.value.id}/stock`, stockForm)
    toast.add({ severity: 'success', summary: 'Berhasil', detail: 'Stok diperbarui', life: 3000 })
    showStockDialog.value = false
    fetchAll()
  } catch (err: any) {
    toast.add({ severity: 'error', summary: 'Gagal', detail: err?.data?.detail || 'Gagal mengubah stok', life: 4000 })
  } finally {
    savingStock.value = false
  }
}

async function openStockLogsModal(item: any) {
  selectedItem.value = item
  showStockLogsDialog.value = true
  stockLogs.value = await api.get<any[]>(`/finance/store/items/${item.id}/stock-logs`)
}

function openOrderDialog() {
  orderForm.student_id = null
  orderForm.initial_status = 'ORDER_MASUK'
  orderForm.payment_method = null
  orderForm.notes = ''
  orderForm.items = [{ item_id: null, qty: 1 }]
  showOrderDialog.value = true
}

function addOrderLine() {
  orderForm.items.push({ item_id: null, qty: 1 })
}

async function submitCreateOrder() {
  const validItems = orderForm.items.filter(it => it.item_id && it.qty > 0)
  if (!orderForm.student_id || validItems.length === 0) {
    toast.add({ severity: 'warn', summary: 'Perhatian', detail: 'Pilih siswa dan minimal 1 item pesanan.', life: 3000 })
    return
  }
  savingOrder.value = true
  try {
    await api.post('/finance/store/orders', {
      student_id: orderForm.student_id,
      initial_status: orderForm.initial_status,
      payment_method: orderForm.payment_method,
      notes: orderForm.notes,
      items: validItems,
    })
    toast.add({ severity: 'success', summary: 'Berhasil', detail: 'Pesanan berhasil dibuat & stok otomatis berkurang.', life: 3000 })
    showOrderDialog.value = false
    activeTab.value = 'orders'
    fetchAll()
  } catch (err: any) {
    toast.add({ severity: 'error', summary: 'Gagal', detail: err?.data?.detail || 'Gagal membuat pesanan', life: 4000 })
  } finally {
    savingOrder.value = false
  }
}

function openStatusModal(order: any) {
  selectedOrder.value = order
  statusForm.status = order.status
  statusForm.payment_method = order.payment_method || 'TUNAI'
  statusForm.receiver_name = order.receiver_name || ''
  statusForm.notes = ''
  showStatusModal.value = true
}

async function submitStatusUpdate() {
  if (!selectedOrder.value) return
  updatingStatus.value = true
  try {
    await api.put(`/finance/store/orders/${selectedOrder.value.id}/status`, statusForm)
    toast.add({ severity: 'success', summary: 'Berhasil', detail: 'Status pesanan diperbarui', life: 3000 })
    showStatusModal.value = false
    fetchAll()
  } catch (err: any) {
    toast.add({ severity: 'error', summary: 'Gagal', detail: err?.data?.detail || 'Gagal mengubah status', life: 4000 })
  } finally {
    updatingStatus.value = false
  }
}

async function openOrderDetail(orderId: number) {
  orderDetail.value = await api.get(`/finance/store/orders/${orderId}`)
  showOrderDetailModal.value = true
}

onMounted(async () => {
  const [unitRes, stRes] = await Promise.all([
    api.get<any[]>('/units'),
    api.get<any[]>('/academic/students', { params: { limit: 1000 } }),
  ])
  units.value = unitRes || []
  students.value = (stRes || []).map(s => ({
    ...s,
    label: `${s.full_name} (${s.nis || 'Tanpa NIS'})`,
  }))
  fetchAll()
})
</script>
