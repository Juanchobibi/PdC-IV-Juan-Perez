# Investigación de Pokémon utilizando PokeAPI

**Herramientas:** Python, `requests` y PokeAPI v2 (`https://pokeapi.co/api/v2/`).

## Criterios utilizados

- Se consideran las **variedades predeterminadas** de cada especie para las preguntas sobre tipos, tamaños y estadísticas, salvo cuando se pide expresamente el mínimo literal de toda la API.
- La **región de Kanto** se define mediante su Pokédex regional, y los Pokémon **introducidos en Johto** corresponden a la segunda generación.
- La altura de PokeAPI se expresa en **decímetros**: `height > 10` significa **más de 1 metro**. El peso se expresa en **hectogramos**: `weight / 10` equivale a kilogramos.
- “No tienen evoluciones” significa **no tener preevolución ni evolución posterior** (cadena de una sola especie), no simplemente ser la etapa final de una línea evolutiva.
- Los resultados se contrastaron con los conjuntos de datos oficiales del proyecto PokeAPI, que pueden actualizarse. El script adjunto consulta directamente la API REST para recalcularlos.

## 1. Clasificación por tipos

### a) ¿Cuántos Pokémon de tipo fuego existen en Kanto?

**Respuesta: 12.** Son: Charmander, Charmeleon, Charizard, Vulpix, Ninetales, Growlithe, Arcanine, Ponyta, Rapidash, Magmar, Flareon y Moltres.

**Método:** se cruza la Pokédex de Kanto con los Pokémon cuyo tipo predeterminado incluye `fire`.

### b) ¿Cuáles son los Pokémon tipo agua con una altura mayor a 10?

**Respuesta: 73 Pokémon**, considerando altura de más de 10 decímetros (>1 m) y una variedad predeterminada por especie.

1. Blastoise, Golduck, Poliwrath, Tentacruel, Slowpoke, Slowbro, Seel, Dewgong, Cloyster, Kingler, Seadra, Seaking, Starmie, Gyarados, Lapras, Kabutops.
2. Croconaw, Feraligatr, Lanturn, Politoed, Quagsire, Slowking, Mantine, Kingdra, Suicune.
3. Swampert, Lombre, Ludicolo, Pelipper, Sharpedo, Wailmer, Wailord, Crawdaunt, Milotic, Sealeo, Walrein, Huntail, Gorebyss, Kyogre.
4. Empoleon, Floatzel, Lumineon, Palkia, Samurott, Seismitoad, Carracosta, Swanna, Frillish (macho), Jellicent (macho), Alomomola, Keldeo (forma ordinaria).
5. Greninja, Barbaracle, Clawitzer, Volcanion, Primarina, Araquanid, Golisopod, Tapu Fini, Inteleon, Barraskewda, Dracovish, Arctovish, Basculegion (macho).
6. Quaxwell, Quaquaval, Wiglett, Wugtrio, Finizen, Palafin (forma Zero), Veluza, Dondozo, Walking Wake.

**Método:** se filtran Pokémon con tipo `water`, se consulta `height` y se conserva `height > 10`. No se incluyen formas alternativas para evitar contar una misma especie varias veces.

## 2. Evoluciones

### a) Selecciona un Pokémon inicial y describe su cadena evolutiva completa

**Pokémon elegido: Bulbasaur (Kanto).**

**Bulbasaur → Ivysaur → Venusaur.**

Bulbasaur evoluciona a Ivysaur a partir del nivel 16, y este evoluciona a Venusaur al nivel 32. La cadena se obtiene a partir del recurso `pokemon-species/bulbasaur/` y su enlace a `evolution-chain/`.

### b) ¿Qué Pokémon de tipo eléctrico no tienen evoluciones?

**Respuesta: 25 Pokémon** que no evolucionan de otro ni evolucionan a otra especie, considerando su variedad predeterminada:

Zapdos, Raikou, Plusle, Minun, Pachirisu, Rotom, Emolga, Stunfisk, Thundurus (forma Incarnate), Zekrom, Dedenne, Togedemaru, Tapu Koko, Xurkitree, Zeraora, Pincurchin, Morpeko (forma Full Belly), Dracozolt, Arctozolt, Regieleki, Sandy Shocks, Iron Hands, Iron Thorns, Miraidon y Raging Bolt.

**Método:** se identifican los Pokémon de tipo `electric`, se consulta su recurso `pokemon-species` y se comprueba que la cadena evolutiva no tenga especies anteriores ni posteriores. Si “sin evoluciones” se interpretara como “no pueden evolucionar más”, la lista también incluiría especies en su fase final, como Raichu.

## 3. Estadísticas de batalla

### a) ¿Cuál es el Pokémon con mayor ataque base de Johto?

**Tyranitar, con 134 puntos de ataque base.**

Se consultan las especies introducidas en la generación II y se ordenan sus valores `stats` de `attack` en orden descendente. No se consideran megaevoluciones o formas especiales posteriores.

### b) ¿Cuál es el Pokémon con la velocidad más alta que no sea legendario?

**Ninjask, con 160 puntos de velocidad base.**

Se compara `speed` de las especies en sus variedades predeterminadas y se excluyen tanto las especies marcadas `is_legendary` como `is_mythical`.

## 4. Extras

### a) ¿Cuál es el hábitat más común entre los Pokémon de tipo planta?

**Hay un empate entre `forest` (bosque) y `grassland` (pradera): 17 especies en cada uno.**

Se cruzan especies de tipo `grass` con los recursos `pokemon-habitat`. De las especies de tipo planta examinadas, **86 no tienen hábitat definido** en los datos oficiales, por lo que no deben tratarse como un hábitat adicional. Es importante mencionar este límite en la conclusión.

### b) ¿Qué Pokémon tiene el menor peso registrado en toda la API?

Se deben distinguir dos resultados:

- **Mínimo literal en todos los registros, incluyendo formas especiales:** `eternatus-eternamax`, con `weight = 0` (0 kg). Es un dato de una forma especial que no representa un peso físico útil.
- **Mínimo positivo entre las variedades predeterminadas:** **0,1 kg**, compartido por **Gastly, Haunter, Flabébé, Cosmog y Kartana**. No existe un único ganador si se toma el peso físico positivo más pequeño.

**Método:** se recorren los registros de `/pokemon/`, se consulta su campo `weight` y se ordena el peso mínimo. Se informa también el menor valor estrictamente positivo para evitar interpretar el cero de una forma especial como el Pokémon más liviano.

## Conclusión

Esta investigación demuestra cómo combinar recursos de PokeAPI mediante solicitudes HTTP, filtrar información por tipo o región, recorrer cadenas evolutivas y ordenar estadísticas numéricas. También muestra la importancia de revisar unidades de medida, valores nulos, empates y formas alternativas para evitar conclusiones incorrectas.

## Referencias

- Documentación oficial de PokeAPI: https://pokeapi.co/docs/v2
- Repositorio oficial de datos de PokeAPI: https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv
- Guía de especies, variedades y formas: https://pokeapi.co/how-tos/pokemon
