import numpy as np
from numpy import linspace, sqrt, roots, zeros, ones
from numpy.linalg import det
from utils import hbar, c
from scipy.special import jv, hankel2, hankel1, yv, jvp, hankel1e, hankel2e

def cylindrical_polarizability_denom(m, x, omega, gamma=1e-2, v_F=1e-3, dfrac=0.1, epsilon_infinity=1, epsilon_B=1):
    # m is the angular momentum
    # x = R*omega/c, where R is the radius, c is the speed of light
    # v_F is the Fermi velocity in units of the speed of light 
    # gamma is the bulk scattering rate, given in units of the plasma frequency
    # omega is the frequency given in units of the plasma frequency
    # dfrac is the dimensionless constant we previously mentioned
    # epsilon_infinity is the polarization from bound electrons/phonons
    # epsilon_B is the permittivity of the environment

    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
                                              # (corresponding to the permittivity of the sphere 
                                              # for epsilon_infinity = 1
    beta = sqrt(3/5)*v_F # Corresponds to pressure forces, valid in the high-frequency limit
    omega_p = 1 # Plasma frequency in the units of the plasma frequency lol...
    D = dfrac*(v_F**2)/omega_p # Diffusion constant
    
    eta_sqrd = beta**2 + D*gamma - 1j*D*omega 
    knl_sqrd = (epsilon/(epsilon_infinity-epsilon))*(1/eta_sqrd)*(1/omega**2)*(1/epsilon_infinity)  
    knl = sqrt(knl_sqrd) # k_nl * R in standard notation will be given by k_nl * x 

    z = x * knl # longitudinal mode's normalized wavenumber
    delta = (m/epsilon_infinity)*(epsilon-epsilon_infinity)*(jv(m, z)/(z*jvp(m, z, 1)))
    # The expression for delta could be numerically unstable in some regions...I have not had issues with this so far though...
    return epsilon+(1+delta)*epsilon_B

# Below, we implement the same function but through the explicit boundary conditions:

def cylindrical_polarizability_denom_mat(m, x, omega, gamma=1e-2, v_F=1e-3, dfrac=0.1, epsilon_infinity=1, epsilon_B=1):
    # m is the angular momentum
    # x = R*omega/c, where R is the radius, c is the speed of light
    # v_F is the Fermi velocity in units of the speed of light 
    # gamma is the bulk scattering rate, given in units of the plasma frequency
    # omega is the frequency given in units of the plasma frequency
    # dfrac is the dimensionless constant we previously mentioned
    # epsilon_infinity is the polarization from bound electrons/phonons
    # epsilon_B is the permittivity of the environment

    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
                                              # (corresponding to the permittivity of the sphere 
                                              # for epsilon_infinity = 1
    beta = sqrt(3/5)*v_F # Corresponds to pressure forces, valid in the high-frequency limit
    omega_p = 1 # Plasma frequency in the units of the plasma frequency lol...
    D = dfrac*(v_F**2)/omega_p # Diffusion constant
    
    eta_sqrd = beta**2 + D*gamma - 1j*D*omega 
    knl_sqrd = (epsilon/(epsilon_infinity-epsilon))*(1/eta_sqrd)*(1/omega**2)*(1/epsilon_infinity)  
    knl = sqrt(knl_sqrd) # k_nl * R in standard notation will be given by k_nl * x 

    z = x * knl # longitudinal mode's normalized wavenumber

    row_1 = [1, -1/(epsilon_infinity*z**2), -1]
    row_2 = [epsilon_infinity*m, -jvp(m, z, 1)/(z*jv(m, z)) , m*epsilon_B]
    row_3 = [0, (epsilon/(epsilon_infinity-epsilon))*(jvp(m, z, 1)/(z*jv(m, z))), epsilon_B*m]

    mat = np.array([row_1, row_2, row_3])
    return det(mat)

# Vectorize the same function as above

cylindrical_polarizability_denom_mat_array = np.vectorize(cylindrical_polarizability_denom_mat, otypes=[complex])


def local_dispersion(m, s, epsilon_1=1, epsilon_2=1, epsilon_infinity=1, gamma=0.01): # s is R_1/R_2, 
    # epsilon_1 (epsilon_2) is the permittivity of the core (environment)
    # epsilon_infinity is the polarization contribution from the bound electrons/phonons
    A = (1-s**(2*m)); B = (epsilon_1 + epsilon_2)*(s**(2*m)+1);
    C = epsilon_1*epsilon_2*(1-s**(2*m))
    epsilons = roots([A, B, C]) 
    omegas = []
    # We now solve for omega/omega_p by noting that this must solve (epsilon_infinity-epsilon)*omega(omega+i*gamma)-1=0, 
    # Meaning it is a quadratic equation ax^2+bx+c, with b = a*(i*gamma)
    for epsilon in epsilons: 
        omegas.append(roots([epsilon_infinity-epsilon, 1j*gamma*(epsilon_infinity-epsilon), -1])[0].item())
    return omegas


def nanoshell_plasmon(m, x_1, x_2, omega, epsilon_1=1, epsilon_2=1, epsilon_infinity=1, gamma=1e-2, v_F=5e-3, dfrac=0.5):
    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
    beta = np.sqrt(3/5) * v_F # Hydrodynamic pressure correction
    D = dfrac * v_F**2 # Diffusion constant 
    eta_sqrd = beta**2 + D * (gamma - 1j*omega)
    knl_sqrd = (omega*(omega + 1j*gamma) - 1/epsilon_infinity) / (eta_sqrd * omega**2)
    knl = np.sqrt(knl_sqrd + 0j)
    
    knl = np.where(knl.imag < 0, -knl, knl)
    z_1 = knl * x_1; z_2 = knl * x_2; ratio = x_2 / x_1 # ratio is ratio of the outer radius to the inner radius

    prefac_1 = (epsilon_1/epsilon_infinity)*(epsilon_infinity-epsilon)/epsilon
    prefac_2 = (epsilon_2/epsilon_infinity)*(epsilon_infinity-epsilon)/epsilon
    A_m = (1/2)*(1+(epsilon_1/epsilon_infinity)+prefac_1*(1-1j*m/z_1))
    B_m = (1/2)*(1-(epsilon_1/epsilon_infinity)-prefac_1*(1+1j*m/z_1))

    rhs_num = epsilon_2*(B_m*(x_1/x_2)**(2*m)+A_m)
    rhs_denom = epsilon_infinity*(B_m*(x_1/x_2)**(2*m)-A_m)

    lhs_denom = epsilon_infinity/epsilon
    lhs_num = 1 - 1j*prefac_2*(m/z_2)

    #return lhs_num/lhs_denom - rhs_num/rhs_denom
    return lhs_num*rhs_denom - rhs_num*lhs_denom    


def nanoshell_plasmon_mat(m, x_1, x_2, omega, epsilon_1=1, gamma=1e-2, v_F=5e-3, dfrac=0.5):
    # omega, gamma are given in units of omega_p, x_1 = R_1*omega/c, x_2 = R_2*omga/c, m is the angular momentum
    beta = np.sqrt(3/5) * v_F # Hydrodynamic pressure correction
    D = dfrac * v_F**2 # Diffusion constant 
    eta_sqrd = beta**2 + D * (gamma - 1j*omega)
    knl_sqrd = (omega*(omega + 1j*gamma) - 1) / (eta_sqrd * omega**2)
    knl = np.sqrt(knl_sqrd + 0j)
    z_1 = knl * x_1; z_2 = knl * x_2; ratio = x_2 / x_1 # ratio is ratio of the outer radius to the inner radius

    def normalized_hankel(z, z_ref, kind):
        """
        Returns:
            H_m(z) / H_m(z_ref)
            H_m'(z) / H_m(z_ref)

        The prime differentiates the numerator with respect to z;
        z_ref is held fixed.
        """
        if kind == 1:
            scaled = hankel1e; phase = np.exp(1j * (z - z_ref))
        else:
            scaled = hankel2e; phase = np.exp(-1j * (z - z_ref))
        h_scaled = scaled(m, z)
        h_next_scaled = scaled(m+1, z)
        denominator = scaled(m, z_ref)
        prefactor = phase/denominator
        value = prefactor*h_scaled
        # H_m'(z) = (m/z)*H_m(z) - H_{m+1}(z)
        derivative = prefactor*((m/z)*h_scaled - h_next_scaled)
        return value, derivative

    # First-kind solution normalized at R1.
    h1_R1, h1_R1_prime = normalized_hankel(z_1, z_1, 1)
    h1_R2, h1_R2_prime = normalized_hankel(z_2, z_1, 1)

    # Second-kind solution normalized at R2.
    h2_R1, h2_R1_prime = normalized_hankel(z_1, z_2, 2)
    h2_R2, h2_R2_prime = normalized_hankel(z_2, z_2, 2)

    row_1 = [-1, 1, 1, -h1_R1/z_1**2, -h2_R1/z_1**2, 0] 
            # Continuity of the potential at the inner boundary 
    row_2 = [0, ratio**m, ratio**(-m), -h1_R2/z_1**2, -h2_R2/z_1**2, -1]
            # Continuity of the potential at the outer boundary 
    row_3 = [-m*epsilon_1, m, -m, -h1_R1_prime/z_1, -h2_R1_prime/z_1, 0]
            # Continuity of the displacement field's normal component at the inner boundary
    row_4 = [0, m*ratio**m, -m*ratio**(-m), -ratio*h1_R2_prime/z_1, -ratio*h2_R2_prime/z_1, m]
            # Continuity of the diplacement field's normal component at the outer boundary
    row_5 = [0, 0, 0, eta_sqrd*z_2*h1_R2_prime, eta_sqrd*z_2*h2_R2_prime, m*x_1**2/omega**2]
            # Zero normal component of the current at the outer boundary
    row_6 = [m*epsilon_1*x_1**2/omega**2, 0, 0, -eta_sqrd*z_1*h1_R1_prime, -eta_sqrd*z_1*h2_R1_prime, 0]
            # Zero normal component of the current at the inner boundary
    mat = np.array([row_1, row_2, row_3, row_4, row_5, row_6],dtype=complex)

    return det(mat)
    
nanoshell_plasmon_mat_array = np.vectorize(nanoshell_plasmon_mat, otypes=[complex])