<script setup lang="ts">
import { computed, ref } from 'vue'
import { PhCloudArrowUp, PhX } from '@phosphor-icons/vue'

const props = defineProps<{ files: File[] }>()
const emit = defineEmits<{ (e: 'update', files: File[]): void }>()

// Depth counter, not a boolean: dragenter/dragleave pairs fire per child
// element, so a boolean flickers when crossing the icon and text nodes.
const dragDepth = ref(0)
const input = ref<HTMLInputElement>()

const dragging = computed(() => dragDepth.value > 0)

function add(list: FileList | File[]) {
  const seen = new Set(props.files.map(f => `${f.name}:${f.size}:${f.lastModified}`))
  const fresh = Array.from(list).filter(f => {
    const k = `${f.name}:${f.size}:${f.lastModified}`
    return !seen.has(k) && seen.add(k)
  })
  if (fresh.length) emit('update', [...props.files, ...fresh])
}
// Made-up figures, served with the page.
const samples = [
  { name: 'sample-scan.png', type: 'image/png', label: 'Use a sample scan' },
  { name: 'sample-sheet.csv', type: 'text/csv', label: 'Use a sample CSV' },
]
const sampleError = ref('')
async function sample(s: { name: string; type: string }) {
  sampleError.value = ''
  try {
    const res = await fetch(`/${s.name}`)
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    emit('update', [new File([await res.blob()], s.name, { type: s.type })])
  } catch {
    sampleError.value = 'The sample did not load. Try again.'
  }
}
function remove(i: number) {
  const next = props.files.slice()
  next.splice(i, 1)
  emit('update', next)
}
function fmt(n: number) {
  return n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${(n / 1e3).toFixed(0)} KB`
}
</script>

<template>
  <div>
    <button
      type="button"
      class="grid w-full place-items-center rounded-md border border-dashed p-6 text-center transition-colors duration-150"
      :class="dragging ? 'border-accent bg-accent/5 text-fg' : 'border-line text-muted hover:border-muted'"
      @click="input?.click()"
      @dragenter.prevent="dragDepth++"
      @dragover.prevent
      @dragleave.prevent="dragDepth = Math.max(0, dragDepth - 1)"
      @drop.prevent="dragDepth = 0; add($event.dataTransfer?.files ?? [])"
    >
      <PhCloudArrowUp :size="26" :class="dragging ? 'text-accent' : 'text-muted'" />
      <span class="mt-2 text-sm">
        <strong class="font-medium text-fg">Click to choose</strong> or drop files
      </span>
      <span class="mt-0.5 text-xs">Images, PDF, XLSX, CSV, JSON or Markdown tables</span>
    </button>
    <input ref="input" type="file" hidden multiple accept="image/*,.pdf,.xlsx,.csv,.tsv,.json,.md,.txt" @change="add(($event.target as HTMLInputElement).files ?? [])">

    <div class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
      <span>No file at hand?</span>
      <button
        v-for="s in samples" :key="s.name" type="button"
        class="text-accent underline underline-offset-2" @click="sample(s)"
      >{{ s.label }}</button>
      <span v-if="sampleError" role="alert" class="text-err">{{ sampleError }}</span>
    </div>

    <div v-if="files.length" class="mt-3">
      <div class="mb-1 flex items-center justify-between">
        <span class="text-xs text-muted">{{ files.length }} queued</span>
        <button class="text-xs text-muted hover:text-err" @click="emit('update', [])">clear all</button>
      </div>
      <ul class="max-h-44 overflow-auto rounded-md border border-line">
        <li
          v-for="(f, i) in files" :key="f.name + i"
          class="flex items-center justify-between gap-2 border-b border-line px-3 py-1.5 text-sm last:border-0 hover:bg-well"
        >
          <span class="truncate font-mono text-xs">{{ f.name }}</span>
          <span class="flex shrink-0 items-center gap-2 text-xs text-muted">
            {{ fmt(f.size) }}
            <button class="text-muted hover:text-err" :aria-label="`remove ${f.name}`" @click="remove(i)">
              <PhX :size="13" />
            </button>
          </span>
        </li>
      </ul>
    </div>
  </div>
</template>
