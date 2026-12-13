LUCIA   /   H01   /   CHESTNUT LOB
Standalone hair asset for Three.js and React Three Fiber

Open Lucia_Chestnut_Lob_H01.glb in a glTF viewer. Play Drape_Idle for a looping six-second motion study. The file is in metres, Y up, +Z forward. Its origin is Lucia V20's Head bone in bind pose. The hairpiece contains no body or clothing.

For live secondary motion in Three.js, use a fresh GLTFLoader instance of the hair asset for each character. Use the actual Three.js bone named Head. Mount once after loading.

import { attachLob } from './ChestnutMotion.mjs'
const motion = attachLob(hairGLTF, avatar.scene.getObjectByName('Head'))

After the character mixer updates each frame, call motion.update(deltaSeconds).
In React Three Fiber use useFrame((_, dt) => motion.update(dt)) after posing.
On cleanup call motion.detach(). Manage resource disposal with your loader.
Leave Drape_Idle stopped while using live motion. Both drive the same joints.

At integration, hide the old hair and its spring controls. Do not hide the head, clothing or earrings. Confirm the selected avatar shares the bind pose and scale before enabling the asset. This archive does not modify any Lucia file.

One opaque double-sided material, 1024 x 512 JPEG, 12,716 triangles, 13 five-joint chains plus anchor. The live controller responds to movement and uses damped rotations. It does not simulate collisions. Check shoulder clearance on the final model, particularly in large turns, head tilts and raised-arm poses.
