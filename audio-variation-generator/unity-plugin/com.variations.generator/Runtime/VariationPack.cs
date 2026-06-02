using UnityEngine;
using System;
using System.Collections.Generic;

namespace AudioVariation.Runtime
{
    [CreateAssetMenu(fileName = "NewVariationPack", menuName = "Audio/Variation Pack")]
    public class VariationPack : ScriptableObject
    {
        public string packName;
        public string category;

        [Serializable]
        public class VariationEntry
        {
            public AudioClip clip;
            public float recommendedWeight = 1.0f;
        }

        public List<VariationEntry> variations = new List<VariationEntry>();

        public AudioClip GetRandomVariation()
        {
            if (variations.Count == 0) return null;
            return variations[UnityEngine.Random.Range(0, variations.Count)].clip;
        }
    }
}
