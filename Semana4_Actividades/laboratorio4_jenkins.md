# Laboratorio 4: Jenkins en Windows

Pasos para instalar Jenkins y conectarlo a este repositorio, siguiendo la guía "Instalación Jenkins" del profesor (Jenkins 2.580.3 con Java 21). Al final, cada commit que subas a GitHub dispara un build en Jenkins.

## Antes de empezar

- **Java:** Jenkins exige Java 21 o 25, y en Windows solo tienes Java 8. Además, tu variable `JAVA_HOME` apunta a `C:\Software 3\jdk-25`, una carpeta que ya no existe. Jenkins no la necesita, pero conviene corregirla después (parte 1, paso 4).
- **Memoria:** tu PC tiene 7,3 GB y WSL ocupa unos 4,8, así que quedan menos de 1 GB libres. Jenkins usa alrededor de 1 GB mientras instala los plugins. Si no vas a usar Hadoop en ese momento, apaga WSL antes de empezar:

  ```powershell
  wsl --shutdown
  ```

  Para volver a levantar Hadoop y Hive, sigue "Si reinicias la PC" en [laboratorio4_spark.md](laboratorio4_spark.md).
- **Puerto:** el 8080 está libre, y Git ya está en el PATH del sistema, que es donde lo busca Jenkins.

---

## Parte 1. Java 21 (Temurin)

Es el mismo JDK que usa la guía (`Eclipse Adoptium\jdk-21...-hotspot`).

1. En PowerShell:

   ```powershell
   winget install EclipseAdoptium.Temurin.21.JDK
   ```

   Windows pedirá permiso de administrador. Si prefieres el instalador gráfico, descárgalo de adoptium.net (Temurin 21 LTS, Windows x64, `.msi`) y deja las opciones por defecto.
2. Cierra y vuelve a abrir PowerShell.
3. Comprueba la versión:

   ```powershell
   java -version
   ```

   Debe decir `openjdk version "21...` y `Temurin`.
4. Corrige el `JAVA_HOME` de tu usuario para que apunte al JDK nuevo. Esto lo puede hacer Claude.

## Parte 2. Instalar Jenkins

1. En jenkins.io/download, en la columna **LTS**, descarga el instalador de **Windows**. La guía usa la 2.580.3. Si la página ofrece una LTS más nueva, sirve igual.
2. Abre el `.msi` y sigue el asistente como en la guía:

   | Pantalla | Qué elegir |
   |---|---|
   | Destination Folder | La que propone (`C:\Program Files\Jenkins\`) |
   | Service Logon Credentials | **Run service as LocalSystem** |
   | Port Selection | `8080` → **Test Port** (sale un check verde) → Next |
   | Select Java home directory | **Change...** y elige `C:\Program Files\Eclipse Adoptium\jdk-21...-hotspot\`. Si propone `C:\Software 3\jdk-25`, cámbialo: esa carpeta no existe |
   | Custom Setup | Déjalo como está. *Firewall Exception* queda desactivado, y así Jenkins solo es accesible desde tu PC |
   | Ready to install | **Install**. Acepta el permiso de administrador → **Finish** |

## Parte 3. Primer ingreso

1. Abre **http://localhost:8080**. Si dice que Jenkins se está iniciando, espera un minuto.
2. **Unlock Jenkins:** la contraseña inicial está en `C:\ProgramData\Jenkins\.jenkins\secrets\initialAdminPassword`. Para leerla, abre PowerShell **como administrador**:

   ```powershell
   Get-Content C:\ProgramData\Jenkins\.jenkins\secrets\initialAdminPassword
   ```

   Pégala en la página. No hace falta compartirla con nadie. La guía también menciona `secret.key`, pero la contraseña que pide la página es la de `initialAdminPassword`.
3. **Plugins:** en la guía se elige **Select plugins to install** y se da **Install** sin cambiar nada. La preselección son los plugins sugeridos (19), entre ellos Git y GitHub. Elegir *Install suggested plugins* da lo mismo. Tarda unos minutos.
4. **Create First Admin User:** tu usuario, contraseña, nombre y correo → **Save and Continue**.
5. **Instance Configuration:** deja `http://localhost:8080/` → **Save and Finish** → **Start using Jenkins**.

## Parte 4. Token de GitHub

El repositorio de la guía es público, así que ahí Jenkins no necesita credenciales. **El tuyo es privado**, y Jenkins necesita un token para leerlo. Lo creas tú en GitHub y solo le das permiso de lectura sobre este repositorio:

1. GitHub → tu foto → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Complétalo así:
   - **Token name:** `jenkins-topicos`
   - **Expiration:** 30 días, o hasta fin de semestre
   - **Repository access:** *Only select repositories* → `Topicos_BigData`
   - **Permissions → Repository permissions → Contents:** *Read-only*. *Metadata* se agrega sola.
3. **Generate token** y cópialo. GitHub lo muestra una sola vez.

(La otra opción es hacer público el repositorio, y entonces no hace falta token. Pero tus trabajos del curso quedarían visibles para cualquiera.)

## Parte 5. Crear la tarea

1. **+ Nueva Tarea** → nombre `Topicos_BigData` → **Crear un proyecto de estilo libre** → **OK**.
2. **General → Descripción:** `Aprendiendo Integración Continua`, como en la guía.
3. **Configurar el origen del código fuente → Git:**
   - **Repository URL:** `https://github.com/Jolufan23/Topicos_BigData.git`
   - **Credentials:** primero **+ Add** → **Jenkins**:
     - **Kind:** *Username with password*
     - **Username:** `Jolufan23`
     - **Password:** el token de la parte 4
     - **ID:** `github-token`
     - Luego **Add**, y elige esa credencial en la lista. El mensaje de error rojo debajo de la URL desaparece.
   - **Branch Specifier:** `*/main`
4. **Triggers:**
   - Marca **GitHub hook trigger for GITScm polling**, como en la guía. Con eso solo no basta: con esa opción, GitHub avisa a Jenkins por internet, y GitHub no puede llegar a `localhost:8080` de tu PC.
   - Marca también **Consultar repositorio (SCM)** y en **Programador** escribe `H/2 * * * *`. Así Jenkins revisa GitHub cada 2 minutos y construye cuando encuentra un commit nuevo.
5. **Build Steps** (opcional; la guía no tiene ninguno): **Añadir un nuevo paso** → **Ejecutar un comando de Windows**:

   ```bat
   git log -1 --oneline
   dir /b
   ```

   Así, la salida de cada build muestra qué commit construyó y qué carpetas trajo.
6. **Save**.

## Parte 6. Probar con un commit

1. Como la tarea no tiene builds todavía, Jenkins suele lanzar el **#1** por su cuenta en el primer chequeo, a los 2 minutos como máximo. También puedes lanzarlo con **Construir ahora**.
2. Haz un commit y súbelo (`git push`). En menos de 2 minutos aparece un build nuevo.
3. Abre el build → **Console Output**. Debe decir `Started by an SCM change` y terminar en `Finished: SUCCESS`. En **Consultar el log del repositorio (SCM)** se ve `Changes found`.

## Capturas para el informe

1. El asistente de instalación: el puerto 8080 y la carpeta de Java 21.
2. La pantalla *Unlock Jenkins* y la de los plugins.
3. *Jenkins is ready* y el panel de inicio.
4. La configuración de la tarea: Git (URL, credencial y rama) y Triggers.
5. La lista de builds con el que disparó tu commit, y su *Console Output*.

## Si algo falla

| Síntoma | Causa probable |
|---|---|
| `Failed to connect to repository ... status code 128` | Falta el token, está mal copiado, venció o no tiene acceso al repositorio |
| El instalador no acepta la carpeta de Java | Elegiste la de Java 8 o la de `jdk-25`. Debe ser la de Temurin 21 |
| `localhost:8080` no abre | El servicio no arrancó. En PowerShell como administrador: `Get-Service Jenkins` y `Restart-Service Jenkins` |
| Jenkins muy lento o se cae al instalar plugins | Falta memoria: apaga WSL (`wsl --shutdown`) mientras tanto |

El servicio de Jenkins arranca solo con Windows. Si no lo vas a usar, puedes detenerlo con `Stop-Service Jenkins` en PowerShell como administrador.
