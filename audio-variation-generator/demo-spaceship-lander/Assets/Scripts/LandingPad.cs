using UnityEngine;

public class LandingPad : MonoBehaviour
{
    public float maxLandingVelocity = 2f;
    public float maxLandingAngle = 15f;

    private void OnCollisionEnter2D(Collision2D collision)
    {
        if (collision.gameObject.CompareTag("Player"))
        {
            float velocity = collision.relativeVelocity.magnitude;
            float angle = Mathf.Abs(collision.transform.eulerAngles.z);
            if (angle > 180) angle = 360 - angle;

            if (velocity <= maxLandingVelocity && angle <= maxLandingAngle)
            {
                Debug.Log("Successful Landing!");
                GameManager.Instance.CompleteLevel(true);
            }
            else
            {
                Debug.Log($"Crash! Velocity: {velocity:F2}, Angle: {angle:F2}");
                GameManager.Instance.CompleteLevel(false);
            }
        }
    }
}
