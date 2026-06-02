using UnityEngine;

[RequireComponent(typeof(Rigidbody2D))]
public class SpaceshipController : MonoBehaviour
{
    [Header("Movement")]
    public float thrustStrength = 5f;
    public float rotationSpeed = 200f;

    [Header("Fuel")]
    public float fuel = 100f;
    public float fuelConsumption = 10f;

    private Rigidbody2D rb;
    private bool isThrusting = false;
    private float rotationInput = 0f;

    void Start()
    {
        rb = GetComponent<Rigidbody2D>();
        rb.gravityScale = 0.5f; // Simulation of lower gravity
    }

    void Update()
    {
        if (fuel > 0)
        {
            isThrusting = Input.GetKey(KeyCode.Space) || Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow);
            rotationInput = -Input.GetAxis("Horizontal");
        }
        else
        {
            isThrusting = false;
            rotationInput = 0;
        }
    }

    void FixedUpdate()
    {
        if (isThrusting)
        {
            rb.AddRelativeForce(Vector2.up * thrustStrength);
            fuel -= fuelConsumption * Time.fixedDeltaTime;
        }

        rb.MoveRotation(rb.rotation + rotationInput * rotationSpeed * Time.fixedDeltaTime);
    }

    public bool IsThrusting => isThrusting;
}
