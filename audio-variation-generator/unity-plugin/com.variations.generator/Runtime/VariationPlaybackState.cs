using System.Collections.Generic;

namespace AudioVariation.Runtime
{
    public sealed class VariationPlaybackState
    {
        private readonly Queue<int> recentIndices = new Queue<int>();

        public int CurrentIndex { get; private set; } = -1;

        public void Reset()
        {
            recentIndices.Clear();
            CurrentIndex = -1;
        }

        internal bool ContainsRecent(int index)
        {
            return recentIndices.Contains(index);
        }

        internal void Record(int index, int maxRecentHistory)
        {
            CurrentIndex = index;

            if (maxRecentHistory <= 0)
            {
                recentIndices.Clear();
                return;
            }

            recentIndices.Enqueue(index);
            while (recentIndices.Count > maxRecentHistory)
            {
                recentIndices.Dequeue();
            }
        }
    }
}
