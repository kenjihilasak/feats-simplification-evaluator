# Por verificar

- **El código no está en esta rama.** El pipeline vive en varios worktrees; la etapa humana y la evaluación por eje siguen sin commit en `feats-codex-02`.
- **COMP y SYNT:** el reporte de degradaciones completas dice que no tienen método (es anterior); los datos de entrenamiento sí los incluyen.
- **Épocas:** `pipeline_v1_plan.md` y las configuraciones dicen 8 épocas para E5 y 1 para los grandes, pero en 10K, semilla 17, la parada temprana cortó a los cuatro modelos dentro de la primera.
- **Trabajos de COMP/SYNT:** la ejecución completa usó un script guardado en `runs/` (`submit_comp_synt_full_gpu.sh`), fuera de Git.
- **Orden 02–04:** deducido del código y los reportes, no de un script único que lo encadene.
- **Unión de ramas:** no se ha comprobado que todas las ramas puedan unirse.
