import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** GLB 하나를 받는다. 연결이 잠깐 끊긴 것이면 두 번까지 다시 해 본다 */
export async function loadGltf(url: string) {
  for (let i = 1; ; i++) {
    try {
      return await loader.loadAsync(url);
    } catch (e) {
      if (i > 2) throw e;
      await new Promise((r) => setTimeout(r, 400 * i));
    }
  }
}
