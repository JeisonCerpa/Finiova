import { useState } from 'react'
import {
  useCategories,
  useCreateCategory,
  useDeleteCategory,
  type Category,
  type CategoryKind,
} from '../api/categories'

const KIND_LABELS: Record<CategoryKind, string> = { income: 'Ingresos', expense: 'Gastos' }

function CategoryTree({
  categories,
  onDelete,
}: {
  categories: Category[]
  onDelete: (id: string) => void
}) {
  const roots = categories.filter((c) => c.parent_id === null)
  const childrenOf = (id: string) => categories.filter((c) => c.parent_id === id)

  return (
    <ul className="space-y-1">
      {roots.map((category) => (
        <li key={category.id}>
          <div className="group flex items-center justify-between rounded-md px-2 py-1 hover:bg-gray-50">
            <span className="text-gray-900">{category.name}</span>
            <button
              type="button"
              onClick={() => onDelete(category.id)}
              className="invisible text-xs text-gray-400 hover:text-red-600 group-hover:visible"
            >
              Eliminar
            </button>
          </div>
          {childrenOf(category.id).map((child) => (
            <div
              key={child.id}
              className="group ml-5 flex items-center justify-between rounded-md px-2 py-1 hover:bg-gray-50"
            >
              <span className="text-gray-600">{child.name}</span>
              <button
                type="button"
                onClick={() => onDelete(child.id)}
                className="invisible text-xs text-gray-400 hover:text-red-600 group-hover:visible"
              >
                Eliminar
              </button>
            </div>
          ))}
        </li>
      ))}
    </ul>
  )
}

export default function Categories() {
  const { data: categories = [], isLoading } = useCategories()
  const createCategory = useCreateCategory()
  const deleteCategory = useDeleteCategory()
  const [form, setForm] = useState({ name: '', kind: 'expense' as CategoryKind, parent_id: '' })
  const [error, setError] = useState('')

  const parents = categories.filter((c) => c.kind === form.kind && c.parent_id === null)

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createCategory.mutateAsync({
        name: form.name,
        kind: form.kind,
        parent_id: form.parent_id || null,
      })
      setForm({ ...form, name: '', parent_id: '' })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  async function onDelete(id: string) {
    if (!window.confirm('¿Eliminar esta categoría?')) return
    try {
      await deleteCategory.mutateAsync(id)
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  if (isLoading) return <p className="text-gray-500">Cargando…</p>

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-semibold text-gray-900">Categorías</h2>

      <form onSubmit={onSubmit} className="flex flex-wrap items-end gap-3 rounded-xl bg-white p-4 shadow-sm">
        <label className="block">
          <span className="mb-1 block text-sm text-gray-700">Nombre</span>
          <input
            type="text"
            required
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm text-gray-700">Tipo</span>
          <select
            value={form.kind}
            onChange={(e) =>
              setForm({ ...form, kind: e.target.value as CategoryKind, parent_id: '' })
            }
            className="rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
          >
            <option value="expense">Gasto</option>
            <option value="income">Ingreso</option>
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-sm text-gray-700">Subcategoría de (opcional)</span>
          <select
            value={form.parent_id}
            onChange={(e) => setForm({ ...form, parent_id: e.target.value })}
            className="rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
          >
            <option value="">—</option>
            {parents.map((parent) => (
              <option key={parent.id} value={parent.id}>
                {parent.name}
              </option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={createCategory.isPending}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          Agregar
        </button>
        {error && (
          <p className="w-full text-sm text-red-600" role="alert">
            {error}
          </p>
        )}
      </form>

      <div className="grid gap-6 sm:grid-cols-2">
        {(['expense', 'income'] as const).map((kind) => (
          <section key={kind} className="rounded-xl bg-white p-5 shadow-sm">
            <h3 className="mb-3 font-medium text-gray-900">{KIND_LABELS[kind]}</h3>
            <CategoryTree
              categories={categories.filter((c) => c.kind === kind)}
              onDelete={onDelete}
            />
          </section>
        ))}
      </div>
    </div>
  )
}
