<?php
// Database connection
$con = mysqli_connect("localhost", "root", "Lleekkhh08&", "users");

if (!$con) {
    die("Database connection failed");
}

$message = "";

if (isset($_POST['sb'])) {
    $fname = mysqli_real_escape_string($con, $_POST['fname']);
    $mail  = mysqli_real_escape_string($con, $_POST['mail']);
    $pass  = $_POST['pass'];
    $cpass = $_POST['cpass'];

    // Password match check
    if ($pass !== $cpass) {
        $message = "Passwords do not match!";
    } else {
        $hashed_pass = password_hash($pass, PASSWORD_DEFAULT);

        $sql = "INSERT INTO users (name, email, password)
                VALUES ('$fname', '$mail', '$hashed_pass')";

        if (mysqli_query($con, $sql)) {
            $message = "Registration successful!";
        } else {
            $message = "Error: Email may already exist";
        }
    }
}
?>

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Register | Profit Pulse</title>
    <link rel="stylesheet" href="../static/style.css">
</head>
<body>

<header>
    <img src="Gemini_Generated_Image_ew82qgew82qgew82-removebg-preview.png" alt="Website Image">
</header>

<main>
    <div class="login-container">
        <h2>Create Account</h2>
        <p>Join Bizlytics & explore Automation Analysis</p>

        <!-- Message -->
        <?php if ($message != "") { ?>
            <p style="color:red;"><?php echo $message; ?></p>
        <?php } ?>

        <form action="" method="POST">
            <div class="input-group">
                <label>Full Name</label>
                <input type="text" placeholder="Enter your full name" required name="fname">
            </div>

            <div class="input-group">
                <label>Email ID</label>
                <input type="email" placeholder="Enter your email" required name="mail">
            </div>

            <div class="input-group">
                <label>Create Password</label>
                <input type="password" placeholder="Create a password" required name="pass">
            </div>

            <div class="input-group">
                <label>Confirm Password</label>
                <input type="password" placeholder="Re-enter password" required name="cpass">
            </div>

            <button class="button-86" type="submit" name="sb">Register</button>
        </form>

        <div class="extra-links">
            <a href="login.php">Already have an account? Login</a>
        </div>
    </div>
</main>

<footer>
    <p>© 2025 Bizlytics — All Rights Reserved</p>
</footer>

</body>
</html>
