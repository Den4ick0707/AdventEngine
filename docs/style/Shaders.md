# Стиль коду: шейдери (GLSL)

Шейдери пишемо на **GLSL** і компілюємо в SPIR-V (`glslc`) під час збірки. Вихідні файли —
`engine_resource/shaders/`, скомпільовані `.spv` — лише в папці збірки, у git не потрапляють.

Автоматичного форматера для GLSL немає — оформлюємо вручну за цим документом. Відступи й дужки — як у C++.
Новий шейдер: `./advent new shader <назва> [--compute]`. Скомпілювати (або стежити): `./advent shaders [--watch]`.

## 1. Файли

| Що | Правило | Приклад |
|---|---|---|
| Назва | `snake_case` + розширення стадії | `mesh.vert`, `mesh.frag`, `bloom_downsample.comp` |
| Розширення | `.vert` `.frag` `.comp` `.geom` `.tesc` `.tese` `.task` `.mesh` | |
| Спільний код (`#include`) | `.glsl` у `shaders/common/` | `common/camera.glsl`, `common/lighting.glsl` |
| Пара шейдерів одного проходу | однакова назва, різні розширення | `sky.vert` + `sky.frag` |

## 2. Назви всередині шейдера

Узгоджено з C++, щоб структури однаково читались з обох боків.

| Що | Правило | Приклад |
|---|---|---|
| Структури, uniform/storage-блоки (тип) | `PascalCase` | `struct Light`, `uniform CameraData` |
| Екземпляр блоку | `camelCase` | `} camera;` |
| Вхідні змінні стадії | `in` + `PascalCase` | `inPosition`, `inUv` |
| Вихідні змінні стадії | `out` + `PascalCase` | `outColor`, `outWorldNormal` |
| Push constants | блок `PushConstants`, екземпляр `pc` | `pc.modelMatrix` |
| Функції, локальні змінні | `camelCase` | `computeShadow()`, `nDotL` |
| Константи | `k` + `PascalCase` | `const uint kMaxLights = 16;` |
| Макроси / `#define` | `UPPER_CASE` | `#define USE_SHADOWS` |
| Семплери і текстури | `camelCase` + суфікс-тип | `albedoTexture`, `shadowMap` |

## 3. Правила

- Перший рядок — `#version 460`.
- **`layout(set = N, binding = M)` та `location` — завжди явно**, ніколи не покладаємося на неявні номери.
- Номери `set` / `binding`, спільні з C++, — в одному місці (`common/bindings.glsl` і відповідний
  заголовок у C++) — щоб не розійшлися.
- Структури, що передаються з C++, повинні мати **те саме розташування в пам'яті** (`std140` / `std430`):
  при зміні структури в C++ — змінити й у GLSL, і навпаки.
- Коментарі — англійською, як у C++.

```glsl
#version 460

#include "common/camera.glsl"

layout(location = 0) in vec3 inPosition;
layout(location = 1) in vec2 inUv;

layout(location = 0) out vec2 outUv;

layout(push_constant) uniform PushConstants {
	mat4 modelMatrix;
} pc;

void main() {
	outUv = inUv;
	gl_Position = camera.viewProjection * pc.modelMatrix * vec4(inPosition, 1.0);
}
```
