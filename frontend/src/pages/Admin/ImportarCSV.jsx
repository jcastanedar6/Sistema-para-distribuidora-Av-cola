import { useState, useRef } from 'react'
import { useMutation } from '@tanstack/react-query'
import api from '../../services/api'
import Button from '../../components/UI/Button'

export default function ImportarCSV() {
  const fileRef = useRef()
  const [resultado, setResultado] = useState(null)

  const importMut = useMutation({
    mutationFn: (file) => {
      const fd = new FormData()
      fd.append('file', file)
      return api.post('/admin/productos/importar-csv', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then((r) => r.data)
    },
    onSuccess: (data) => setResultado(data),
    onError: (err) => setResultado({ error: err.response?.data?.detail || 'Error al importar' }),
  })

  const handleFile = (e) => {
    const file = e.target.files?.[0]
    if (file) importMut.mutate(file)
  }

  return (
    <div className="p-6 max-w-2xl mx-auto">
      <h1 className="text-xl font-bold text-gray-900 mb-2">Importar Productos — CSV</h1>
      <p className="text-sm text-gray-500 mb-6">
        Cargá masivamente productos desde un archivo CSV hacia MySQL.
      </p>

      <div className="bg-white rounded-xl border p-6 mb-6">
        <h2 className="font-semibold text-gray-800 mb-3">Formato requerido</h2>
        <pre className="bg-gray-50 rounded-lg p-4 text-xs text-gray-700 overflow-x-auto">
{`codigo,nombre,tipo,unidad_medida,precio_venta
POLL-001,Pollo entero,carnico,kg,35.00
POLL-002,Pechuga sin hueso,carnico,kg,55.00
EMP-001,Salchicha empacada 500g,empacado,unidad,28.50`}
        </pre>
      </div>

      <div
        className="border-2 border-dashed border-gray-300 rounded-xl p-10 text-center cursor-pointer
          hover:border-brand-red transition-colors"
        onClick={() => fileRef.current?.click()}
      >
        <p className="text-gray-600 font-medium">Hacé clic para seleccionar el CSV</p>
        <p className="text-sm text-gray-400 mt-1">o arrastrá el archivo aquí</p>
        <input ref={fileRef} type="file" accept=".csv" className="hidden" onChange={handleFile} />
      </div>

      {importMut.isPending && (
        <div className="mt-4 text-center text-gray-500 text-sm">Importando...</div>
      )}

      {resultado && !resultado.error && (
        <div className="mt-4 bg-green-50 border border-green-200 rounded-xl p-4">
          <p className="text-green-800 font-medium">
            ✓ {resultado.importados} productos importados correctamente
          </p>
          {resultado.errores?.length > 0 && (
            <div className="mt-2">
              <p className="text-sm text-orange-700 font-medium">
                {resultado.errores.length} errores:
              </p>
              {resultado.errores.map((e, i) => (
                <p key={i} className="text-xs text-orange-600">
                  {e.fila}: {e.error}
                </p>
              ))}
            </div>
          )}
        </div>
      )}

      {resultado?.error && (
        <div className="mt-4 bg-red-50 border border-red-200 rounded-xl p-4">
          <p className="text-red-700">{resultado.error}</p>
        </div>
      )}
    </div>
  )
}
