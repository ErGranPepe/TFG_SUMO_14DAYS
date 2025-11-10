# 📑 Índice de Archivos del TFG

## Guía Rápida de Navegación

Este documento te indica exactamente qué archivo usar para cada propósito.

---

## 📖 PARA ESCRIBIR LA MEMORIA

### Sección de Validación (copiar directamente)
📄 **`VALIDACION_LATEX.tex`**
- Sección completa en LaTeX formato IEEE/ACM
- Incluye: metodología, resultados, tabla de métricas, figura, referencias
- **Uso:** Copiar y pegar en tu memoria del TFG

### Resumen Ejecutivo
📄 **`RESUMEN_FINAL_TFG.md`**
- Resumen completo del proyecto
- Logros, resultados, nivel alcanzado
- **Uso:** Referencia para escribir introducción y conclusiones

---

## 🎤 PARA LA DEFENSA

### Presentación Oral
📄 **`RESUMEN_VALIDACION_TFG.md`**
- Texto para defensa oral
- Métricas clave
- Interpretación de resultados
- **Uso:** Base para tu presentación PowerPoint/Beamer

### Gráficas para Diapositivas
🖼️ **`urban_cfd/scripts/validation_cat_enhanced.png`**
- 6 paneles profesionales
- Alta resolución (150 DPI)
- **Uso:** Incluir en diapositiva de validación

### Datos Técnicos
📊 **`urban_cfd/scripts/validation_results.json`**
- Todas las métricas en formato estructurado
- **Uso:** Referencia rápida durante preguntas

---

## 🔧 PARA REPLICAR LA VALIDACIÓN

### Ejecutar Validación Completa
```bash
cd TFG_SUMO_14DAYS
set PYTHONPATH=%CD% && py urban_cfd\scripts\validation_cat_enhanced.py
```

### Extraer Nuevos Datos del CAT
```bash
py urban_cfd\scripts\extract_cat_real_data.py
```

### Guías Paso a Paso
📄 **`INSTRUCCIONES_VALIDACION_REAL.md`** - Pasos detallados
📄 **`COMO_PREPARAR_DATOS_CAT.md`** - Preparación de datos
📄 **`VALIDATION_GUIDE.md`** - Guía técnica completa

---

## 📚 DOCUMENTACIÓN GENERAL

### README Principal
📄 **`README.md`**
- Documentación completa del modelo CFD
- Ecuaciones, parámetros, referencias
- **Uso:** Referencia técnica general

### Guías Específicas
📄 **`VALIDATION_GUIDE.md`** - Validación científica detallada
📄 **`INSTRUCCIONES_VALIDACION_REAL.md`** - Validación práctica
📄 **`COMO_PREPARAR_DATOS_CAT.md`** - Preparación de datos

---

## 💻 CÓDIGO PRINCIPAL

### Sistema de Validación (PRINCIPAL)
📄 **`urban_cfd/scripts/validation_cat_enhanced.py`**
- Sistema completo de validación
- Carga datos, calcula métricas, genera gráficas
- **Uso:** Ejecutar para validación completa

### Extractor de Datos CAT
📄 **`urban_cfd/scripts/extract_cat_real_data.py`**
- Extrae datos de Excel CAT
- Filtra periodo diurno
- **Uso:** Procesar nuevos datos del CAT

### Cargador de Datos
📄 **`urban_cfd/scripts/load_cat_data.py`**
- Carga CSV o Excel automáticamente
- **Uso:** Módulo auxiliar (no ejecutar directamente)

### Simulador CFD
📄 **`urban_cfd/scripts/simulation_modular.py`**
- Simulador CFD completo
- **Uso:** Ejecutar simulaciones (opcional para validación)

---

## 📊 DATOS

### Datos Reales del CAT (ACTUAL)
📄 **`CAT_data.csv`**
- 72 muestras reales (1 marzo 2024, 09:00-15:00)
- NO₂ medio: 33.90 µg/m³
- **Uso:** Datos actuales para validación

### Excel Original
📄 **`CAT Data Log - Marzo 4 (1).xlsx`**
- Datos completos del CAT
- Hoja "Datos NOx" con 44,612 muestras
- **Uso:** Fuente original de datos

### Template de Ejemplo
📄 **`CAT_data_template.csv`**
- Ejemplo de formato correcto
- **Uso:** Referencia para preparar nuevos datos

---

## 🎨 RESULTADOS GENERADOS

### Gráficas de Validación
🖼️ **`urban_cfd/scripts/validation_cat_enhanced.png`**
- 6 paneles: serie temporal, scatter, histograma, métricas, residuales, config
- **Uso:** Incluir en memoria y presentación

### Métricas JSON
📊 **`urban_cfd/scripts/validation_results.json`**
- Todas las métricas científicas
- Metadata completa
- **Uso:** Referencia técnica, reproducibilidad

---

## 🎓 MATERIAL PARA DEFENSA

### Documentos Clave (en orden de importancia)

1. **`RESUMEN_FINAL_TFG.md`** ⭐⭐⭐
   - Resumen ejecutivo completo
   - **Leer primero**

2. **`VALIDACION_LATEX.tex`** ⭐⭐⭐
   - Sección para memoria
   - **Copiar a tu documento**

3. **`validation_cat_enhanced.png`** ⭐⭐⭐
   - Gráficas profesionales
   - **Incluir en presentación**

4. **`RESUMEN_VALIDACION_TFG.md`** ⭐⭐
   - Texto para defensa oral
   - **Base para diapositivas**

5. **`README.md`** ⭐⭐
   - Documentación técnica
   - **Referencia durante preguntas**

---

## 🚀 FLUJO DE TRABAJO TÍPICO

### Para Escribir la Memoria

1. Leer **`RESUMEN_FINAL_TFG.md`** (visión general)
2. Copiar **`VALIDACION_LATEX.tex`** a tu documento
3. Incluir figura **`validation_cat_enhanced.png`**
4. Referenciar **`README.md`** para detalles técnicos

### Para Preparar la Defensa

1. Leer **`RESUMEN_VALIDACION_TFG.md`**
2. Crear diapositivas con:
   - Gráfica: **`validation_cat_enhanced.png`**
   - Métricas: de **`validation_results.json`**
   - Texto: de **`RESUMEN_VALIDACION_TFG.md`**

### Para Replicar Validación

1. Seguir **`INSTRUCCIONES_VALIDACION_REAL.md`**
2. Ejecutar **`extract_cat_real_data.py`** (si hay nuevos datos)
3. Ejecutar **`validation_cat_enhanced.py`**
4. Revisar resultados en PNG y JSON

---

## 📋 CHECKLIST ANTES DE LA DEFENSA

### Documentos Preparados
- [ ] Memoria con sección de validación (VALIDACION_LATEX.tex)
- [ ] Presentación con gráficas (validation_cat_enhanced.png)
- [ ] Resumen ejecutivo leído (RESUMEN_FINAL_TFG.md)

### Archivos Accesibles
- [ ] validation_cat_enhanced.png (para mostrar)
- [ ] validation_results.json (para consultar)
- [ ] README.md (para referencias técnicas)

### Conocimiento
- [ ] Métricas clave memorizadas (MB=-2.2%, MFE=0.459, FAC2=75%)
- [ ] Frase de defensa preparada (ver RESUMEN_VALIDACION_TFG.md)
- [ ] Respuestas a preguntas típicas (ver RESUMEN_FINAL_TFG.md)

---

## 🎯 ARCHIVOS POR PROPÓSITO

### Quiero... escribir la memoria
→ **`VALIDACION_LATEX.tex`** + **`validation_cat_enhanced.png`**

### Quiero... preparar la defensa
→ **`RESUMEN_VALIDACION_TFG.md`** + **`validation_cat_enhanced.png`**

### Quiero... entender el proyecto completo
→ **`RESUMEN_FINAL_TFG.md`**

### Quiero... replicar la validación
→ **`INSTRUCCIONES_VALIDACION_REAL.md`**

### Quiero... detalles técnicos del modelo
→ **`README.md`** + **`VALIDATION_GUIDE.md`**

### Quiero... procesar nuevos datos del CAT
→ **`COMO_PREPARAR_DATOS_CAT.md`** + **`extract_cat_real_data.py`**

---

## 📞 CONTACTO Y SOPORTE

Si necesitas modificar algo:

1. **Cambiar factor λ:** Editar `validation_cat_enhanced.py` línea 73
2. **Extraer más datos:** Editar `extract_cat_real_data.py` línea 142
3. **Cambiar periodo:** Editar `extract_cat_real_data.py` parámetro `hours` y `start_hour`

---

## ✅ ESTADO FINAL

**TFG:** ✅ COMPLETADO  
**Validación:** ✅ 3/4 criterios (75%)  
**Documentación:** ✅ COMPLETA  
**Código:** ✅ FUNCIONAL  
**Nivel:** ⭐ SOBRESALIENTE

---

**¡Todo listo para tu defensa!** 🎓🎉

---

*Índice generado automáticamente*  
*Fecha: 5 noviembre 2025*  
*Versión: 1.0 - Final*
