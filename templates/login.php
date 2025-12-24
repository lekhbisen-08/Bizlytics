<?php
session_start();

// Database connection
$con = mysqli_connect("localhost", "root", "Lleekkhh08&", "users");

if (!$con) {
    die("Database connection failed");
}

$error = "";

if (isset($_POST['login'])) {
    $email = mysqli_real_escape_string($con, $_POST['email']);
    $pass  = $_POST['password'];

    // Fetch user by email
    $sql = "SELECT * FROM users WHERE email='$email'";
    $result = mysqli_query($con, $sql);

    if (mysqli_num_rows($result) == 1) {
        $user = mysqli_fetch_assoc($result);

        // Verify password
        if (password_verify($pass, $user['password'])) {
            // Login success
            $_SESSION['user_id'] = $user['id'];
            $_SESSION['user_name'] = $user['name'];
            $_SESSION['user_email'] = $user['email'];

            header("Location: home.html");
            exit();
        } else {
            $error = "Please Re-check the password";
        }
    } else {
        $error = "You are not registered";
    }
}
?>

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login | Bizlytics</title>
    <link rel="stylesheet" href="../static/style.css">
</head>
<body>

<header>
    <img src="Gemini_Generated_Image_ew82qgew82qgew82-removebg-preview.png" alt="Website Image">
</header>

<main>
    <div class="login-container">
        <h2>Welcome Back</h2>
        <p>Login to boost your productivity</p>

        <!-- Error message -->
        <?php if ($error != "") { ?>
            <p style="color:red;"><?php echo $error; ?></p>
        <?php } ?>

        <form action="" method="POST">
            <div class="input-group">
                <label>Email ID</label>
                <input type="email" placeholder="Enter your email" required name="email">
            </div>

            <div class="input-group">
                <label>Password</label>
                <input type="password" placeholder="Enter your password" required name="password">
            </div>
            
            <button class="button-86" type="submit" name="login">Login</button>
            
        </form>

        <div class="extra-links">
          <a href="forgot_password.php">Forgot Password?</a>
          <a href="registration.php">Join Us</a>
        </div>

    </div>
</main>

<footer>
    <p>© 2025 Bizlytics — All Rights Reserved</p>
</footer>

</body>
</html>
